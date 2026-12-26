"""PC only. Replay C-63's two relative edges and probe the ESP stop deadline separately.

Run via pytest. This is a model of the samples, not a UART capture or a measurement
of the time from issuing DISARM to receiving the first zero-speed report.
"""
from pathlib import Path
import subprocess
import sys

TESTS = Path(__file__).resolve().parents[5] / '03_Firmware/tests'
sys.path[:0] = [str(TESTS), str(TESTS / 'air_drive_c48')]
from test_c48 import FLAG, boards, bridge, c25, driver, end_fields, exercise, gate, old


def test_c63_two_edges(boards):
    """Use synthetic forward counts and a 100 ms speed window on the host."""
    stm, esp = boards
    edges = [(31, 'o'), (41, 'o'), (51, 'o'), (55, 'q'), (65, 'q')]

    def sample(t, op='.'):
        off = int(stm.status[6])
        reply = []
        while off and edges and off + edges[0][0] <= t:
            dt, edge = edges.pop(0)
            assert stm.status[2:4] == ['0', '0']
            reply += stm(off + dt, edge)
            assert stm.status[2:4] == ['0', '0']
        reply += stm(t, op)
        sample.status = stm.status
        return reply

    result, active, commands, status = exercise((sample, esp), 'R')
    log = end_fields(stm)
    assert not edges and len(active) == 500 and int(log['off']) - int(log['on']) == 5000
    assert status[1:4] == ['0', '0', '0'] and commands.count(old.STOP) == 1
    assert log['phase'] == '6' and log['reason'] == 'reverse' and log['back'] == '55'
    assert int(log['bprev']) - 1 == int(log['prev']) == int(log['count']) + 1
    assert int(log['bcps']) > 0 and int(log['cps']) > 0
    assert int(log['end']) - int(log['off']) == 65
    # With prompt zero-speed telemetry, this same abort still gets stop proof.
    assert result['reason'] == 'new_offer' and result['phase'] == 'LINK_ABORTED'
    assert result['proof47']['stage'] == 3


def test_c63_first_still_report_deadline(bridge, tmp_path):
    """Actual ESP decision functions with simulated local elapsed times."""
    unit = bridge.with_suffix('.c').read_text()
    assert unit.count('int main(int argc, char **argv)') == 1
    unit = unit.split('int main(int argc, char **argv)')[0]
    probe = tmp_path / 'probe.c'
    probe.write_text(unit + r"""
int main(void) {
    /* STM32 timestamps of the two nonzero reports are from C-63.
       The following zero-speed reports and all arrival delays are synthetic. */
    for (unsigned delay=8; delay<=9; ++delay) {
        memset(&dp, 0, sizeof(dp));
        dp.phase = DP_STOP_TEL;
        dp.waiting = true;
        dp.base = 3492671255U;
        dp.failure = "new_offer";
        dp.sent_at = 1000;
        dp.last_ack_tick = 45445;
        stm_telemetry_t tel = {
            .valid=true, .encoder_valid=true, .last_seq=3492675350U,
            .right_count=2296, .state="DISARMED"
        };
        int speed[] = {200,-20,0,0};
        for (unsigned i=0; i<4; ++i) {
            unsigned since_ack = 91U + 100U*i;
            tel.t_ms = dp.last_ack_tick + since_ack;
            tel.encoder_t_ms = tel.t_ms - 4U;
            tel.right_cps = speed[i];
            link44_tel_locked(&tel, dp.sent_at + since_ack + delay);
            if (i<2) assert(dp.phase == DP_STOP_TEL && !dp.off_seen && !dp.have_zero);
            if (i==2 && delay==8) assert(dp.have_zero && dp.off_seen);
        }
        assert(dp.phase == (delay==8 ? DP_ABORTED : DP_UNCONFIRMED));
        assert(!strcmp(dp.failure, "new_offer"));
    }
    return 0;
}
""")
    exe = tmp_path / 'probe'
    esp = c25.pc.ESP.parent
    subprocess.run([*c25.FLAGS, FLAG, '-Wno-unused-function', '-I', bridge.parent, '-I', esp,
                    '-I', c25.HERE, probe, *sorted(esp.glob('wifi_control_*.c')), '-o', exe],
                   check=True, timeout=25)
    subprocess.run([exe], cwd=tmp_path, check=True, timeout=5)
