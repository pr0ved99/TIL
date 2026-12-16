"""PC-only timing experiment. Vary receipt of the first zero-speed report after W release."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import verify
from check_trace60_board import inspect
from timing57 import esp_rx, tel_literal

# Run the current ESP stop functions in the existing native test harness. Begin at
# DISARM dispatch. Synthesise the validated ACK from the trace and echoed sequence.
TEST = r'''
static void release60(void)
{
    const stm_telemetry_t reports[] = {REPORTS60};
    const uint64_t rx[] = {RX60};
    const uint64_t sent = SENT60;
    const unsigned extra[] = {0, 38, 39};
    const dp_phase_t expected[] = {DP_ABORTED, DP_ABORTED, DP_UNCONFIRMED};
    assert(WIFI_CONTROL_STOP_CONFIRM_MS == 300U);
    for (unsigned run=0; run<3; ++run) {
        memset(&dp, 0, sizeof dp);
        memset(&pv_trace, 0, sizeof pv_trace);
        dp.base = reports[0].encoder_arm_seq - 1U;
        dp.plan.target = DP_LEFT;
        dp.phase = DP_STOP;
        dp.waiting = true;
        dp.failure = "released";
        dp.sent_at = sent;
        dp.last_tel_at = rx[0];
        dp.last_tel_tick = dp.last_ack_tick = reports[0].t_ms;
        pv_trace.seq = dp.base + 1U;
        trace58_after_locked(DP_STOP, NULL, sent);

        char ack[100];
        int n=snprintf(ack, sizeof ack, "ACK,seq=%" PRIu32 ",type=DISARM,t_ms=ACKSTM60", reports[1].last_seq);
        assert(n>0 && n<(int)sizeof ack);
        dp_reply(ack, ACKESP60);
        trace58_after_locked(DP_STOP, NULL, ACKESP60);
        assert(dp.phase==DP_STOP_TEL);
        for (unsigned i=1; i<=3; ++i) {
            dp_phase_t before=dp.phase;
            assert(before==DP_STOP_TEL);
            uint64_t now=rx[i]+(i==3 ? extra[run] : 0);
            dp_tel(&reports[i], now);
            trace58_after_locked(before, &reports[i], now);
        }
        assert(dp.phase==expected[run]);
        assert(pv_trace.write_esp==sent && pv_trace.ack_esp==ACKESP60);
        assert(pv_trace.off_esp==rx[1] && pv_trace.zero_esp==rx[3]+extra[run]);
        assert(pv_trace.end_esp==pv_trace.zero_esp);
        printf("Host replay: delay +%u ms, zero sample received at +%u ms, %s\n",
            extra[run], (unsigned)(pv_trace.zero_esp-sent),
            dp.phase==DP_ABORTED ? "ABORTED" : "UNCONFIRMED");
    }
}
'''


def replay(timing, samples):
    window = [samples[t] for t in range(timing['off_stm']-100, timing['zero_stm']+1, 100)]
    assert len(window)==4 and [esp_rx(x)-timing['write_esp'] for x in window]==[-37,61,161,261]
    test = (TEST.replace('REPORTS60', ',\n'.join(map(tel_literal, window)))
                .replace('RX60', ','.join(str(esp_rx(x)) for x in window))
                .replace('SENT60', str(timing['write_esp']))
                .replace('ACKSTM60', str(timing['ack_stm']))
                .replace('ACKESP60', str(timing['ack_esp'])))
    native = verify.native

    def inject(*args, **kwargs):
        anchor = 'void pc_launch(unsigned offset)\n{'
        return verify.change(native(*args, **kwargs), anchor,
                             test+'\n'+anchor+'\n    release60(); exit(0);')

    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        with patch.object(verify, 'native', inject):
            verify.build(work)
        command = [str(work/'pair'), 'ok','0','1','91','93','1','860','64','PASS','1','1']
        lines = subprocess.check_output(command, cwd=work, text=True, timeout=10)
        assert lines.count('Host replay:')==3
        print(lines, end='')


def simulate_keyup():
    """Synthetic controller and UART timing for the pre-trial UI check."""
    from check_trace58 import sample_observer
    from trace58 import summarize

    native = verify.native

    def observe(*args, **kwargs):
        return sample_observer(native(*args, **kwargs))

    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        with patch.object(verify, 'native', observe):
            page = verify.build(work)
        with verify.web.Chrome(work) as chrome:
            out = verify.run(work, chrome, page, 'keyup', 'DOWN', sign=1, lo=100, hi=100,
                             want='ABORTED', target=1)
        rows = []
        for line in (work/'observer.txt').read_text().splitlines():
            t, raw = line.split(' ', 1)
            state = json.loads(raw)
            assert state.pop('ticket') == 0
            rows.append((None, int(t)/1000, state))
        result = summarize(rows)
        assert result['phase']=='ABORTED' and result['reason']=='released'
        assert result['timing']['write_to_zero_ms'] is not None
        print('PC mock output', out)
        print('simulated', result)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true', help='Run the synthetic Chrome test only')
    if parser.parse_args().browser:
        simulate_keyup()
    else:
        replay(*inspect())
