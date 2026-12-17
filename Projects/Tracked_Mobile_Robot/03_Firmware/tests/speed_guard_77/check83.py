"""SENSOR-LINK-83. Build PC fixtures from the proposed blocks or saved files.
Only temporary PC files and the dated evidence directory are written.
"""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check81 as prev
import replay82 as real
from check81 import STM, ESP, HDR, c, old, test, legacy, Client

OUT = prev.OUT.with_name('2026-12-17_sensor_link_83')
MAIN = c.CORE/'Src/main.c'
HEADER = c.CORE/'Inc/uart_mvp_protocol.h'
PROTOTYPE = '''#if TMR_LINK_DIAGNOSTICS_ENABLED
uint16_t uart_mvp_take_rx_trace(char *line, uint16_t capacity);
#endif'''
USB = '''#if TMR_DUTY_BENCH_ENABLED
  static uint16_t rx_len;
  bool retry = rx_len != 0U;
  if (!retry) rx_len = uart_mvp_take_rx_trace(line, sizeof line);
  if (rx_len) {
    if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, rx_len) == HAL_OK) {
      rx_len = 0U;
    } else {
      ++link_usb_errors;
      if (retry) rx_len = 0U;
    }
    return;
  }
#endif'''

BEGIN = '/* Match only the incomplete KEEP'
END = 'static bool preview_message('
LOGIC = r'''/* Foreground only. Keep the decision inputs until USB is ready. */
#if TMR_LINK_DIAGNOSTICS_ENABLED
static struct {
    const char *why;
    uint32_t arm, tick, age, waiting;
    unsigned reports, len, queued, held;
} rx83;

uint16_t uart_mvp_take_rx_trace(char *line, uint16_t capacity)
{
    if (!rx83.why || s_state == ROBOT_ARMED || !line || !capacity) return 0U;
    int n = snprintf(line, capacity,
        "RX_UPDATE,arm=%lu,t_ms=%lu,reports=%u,why=%s,len=%u,queued=%u,"
        "age_ms=%lu,held=%u,waiting=%lu\r\n",
        (unsigned long)rx83.arm, (unsigned long)rx83.tick, rx83.reports,
        rx83.why, rx83.len, rx83.queued, (unsigned long)rx83.age,
        rx83.held, (unsigned long)rx83.waiting);
    if (n <= 0 || n >= capacity) return 0U;
    rx83.why = NULL;
    return (uint16_t)n;
}
#endif

static bool rx_abort83(uint32_t now, const char *why, unsigned queued, uint32_t age)
{
#if TMR_LINK_DIAGNOSTICS_ENABLED
    rx83.why = why;
    rx83.arm = preview.arm;
    rx83.tick = now;
    rx83.age = age;
    rx83.waiting = speed.waiting_keep;
    rx83.reports = reports69;
    rx83.len = s_line_len;
    rx83.queued = queued;
    rx83.held = speed.held;
#else
    (void)why;
    (void)queued;
    (void)age;
#endif
    bench_fault(DUTY_RX_UPDATE, 0U, now);
    return false;
}

/* NULL permits the same one-sample hold as before. No lease renewal. */
static const char *keep_block83(unsigned queued)
{
    if (queued) return "queued";
    if (s_line_len < 2U) return "short";
    if (preview.seq == UINT32_MAX) return "seq_limit";
    char expected[56];
    int n = snprintf(expected, sizeof expected, "%c,5,%d,DUTY_KEEP,seq=%lu,arm=%lu",
                     mode70, tag69, (unsigned long)preview.seq + 1UL,
                     (unsigned long)preview.arm);
    if (n <= 0 || (size_t)n >= sizeof expected || s_line_len > (size_t)n ||
        memcmp(s_line, expected, s_line_len)) return "prefix";
    return NULL;
}

static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now)
{
    const int16_t left = expected68(&next, &proposed, 0);
    const int16_t right = expected68(&next, &proposed, 1);
    const bool changed = left != expected68(&preview.trial, &speed, 0) ||
                         right != expected68(&preview.trial, &speed, 1);
    const bool pending = s_line_len || ring_buffer_available(&s_rx_rb);
    if (!left && !right) {
        if (changed) motor_output_stop_all();
    } else {
        if (speed.waiting_keep) {
            uint32_t age = now - speed.loop.window_ms;
            if (age > 5U || preview.seq != speed.waiting_keep) {
                unsigned queued = ring_buffer_available(&s_rx_rb);
                const char *why = age > 5U ? "timeout" : keep_block83(queued);
                if (why) return rx_abort83(now, why, queued, age);
            } else {
                proposed.waiting_keep = 0U;
            }
        }
        const bool update = speed.tracking && proposed.tracking &&
                            proposed.loop.result.status == P67_COMPUTED;
        if (update) proposed.held = false;
        if (pending && (changed || proposed.tracking != speed.tracking)) {
            if (proposed.tracking != speed.tracking || !speed.tracking) {
                duty_reason_t reason = proposed.tracking != speed.tracking ?
                                       DUTY_RX_ATTACH : DUTY_RX_START;
                bench_fault(reason, 0U, now);
                return false;
            }
            uint32_t age = now - proposed.loop.window_ms;
            unsigned queued = ring_buffer_available(&s_rx_rb);
            const char *why = !update ? "no_update" :
                              !reports69 ? "first" :
                              mode70 == MODE70_OFF ? "off" :
                              speed.held ? "repeat" :
                              age > 5U ? "old_sample" : keep_block83(queued);
            if (why) return rx_abort83(now, why, queued, age);
            /* Advance the sample, keep the applied pair and freeze I. */
            proposed.loop.result.pm[0] = speed.loop.result.pm[0];
            proposed.loop.result.pm[1] = speed.loop.result.pm[1];
            proposed.ctl = speed.ctl;
            proposed.waiting_keep = preview.seq + 1U;
            proposed.held = true;
        } else if (changed && (left < -100 || left > 100 || right < -100 || right > 100 ||
                   !preview_live(HAL_GetTick()) || motor_output_set_signed(left, right) != HAL_OK)) {
            bench_fault(DUTY_OUTPUT, 0U, now);
            return false;
        }
    }
    if (pending && next.phase == DUTY_DONE) return false;
    preview.trial = next;
    speed = proposed;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}'''


def sources(installed=False):
    if installed:
        src = {p:p.read_text() for p in (MAIN, HEADER, STM, HDR, ESP)}
        expected = json.loads((OUT/'expected.json').read_text())
        # Accept the saved main.c without the two blank lines around the
        # USB block. Compare only. The host runs the original saved text.
        if prev.digests(src) != expected:
            spaced = c.change(src[MAIN], '\n'+USB+'\n', '\n\n'+USB+'\n\n')
            assert prev.digests({**src, MAIN:spaced}) == expected, 'Unexpected source changes'
        return src
    src = prev.candidate(True)
    start = src[STM].index(BEGIN)
    end = src[STM].index(END, start)
    assert src[STM][start:end].strip() == prev.BLOCK
    src[STM] = src[STM][:start] + LOGIC + '\n\n' + src[STM][end:]
    anchor = 'void uart_mvp_speed_snapshot(uint32_t sample, uint32_t tim3, uint32_t tim5);'
    src[HEADER] = c.change(HEADER.read_text(),anchor,anchor+'\n'+PROTOTYPE)
    anchor = '  if (HAL_UART_GetState(&huart2) != HAL_UART_STATE_READY) {\n    return;\n  }'
    src[MAIN] = c.change(MAIN.read_text(),anchor,anchor+'\n\n'+USB)
    return src


def regression(src,out):
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        prev.fixture(w,src)
        prev.instrument(w)
        prev.replay_runs(w,out)
        prev.fault_runs(w,out)
    prev.regress(src,out)
    prior = sorted((prev.OUT/'installed').glob('*.csv'))
    assert len(prior) == 12
    for p in prior:
        assert p.read_bytes() == (out/p.name).read_bytes(), p.name
    print('81 baseline 12 CSVs equivalent')


def usb_monitor(w):
    """Watch the real link_diagnostics_process via the PC's USB mock."""
    host = w/'stm.c'
    src = c.change(host.read_text(), '        assert(n < sizeof saved);', r'''
        if (n>=10U && !memcmp(p,"RX_UPDATE,",10U)) {
            static unsigned attempts;
            assert(n<224U && p[n-2]=='\r' && p[n-1]=='\n');
            assert(!compare[0] && !compare[1]);
            ++attempts;
            printf("SEND83 %u %u\n",step,attempts);
            if (strstr(scenario,"_failall") || (attempts==1 && strstr(scenario,"_failonce")))
                return HAL_ERROR;
        }
        assert(n < sizeof saved);''')
    src = c.change(src,'            strncat(usb, (const char *)outgoing, tx_size);',r'''
            if (tx_size>=10U && !memcmp(outgoing,"RX_UPDATE,",10U))
                printf("USB83 %u %.*s",step,(int)tx_size,(const char *)outgoing);
            if (tx_size>=4U && !memcmp(outgoing,"ENC,",4U))
                printf("ENC83 %u\n",step);
            strncat(usb, (const char *)outgoing, tx_size);''')
    # Delay only USB ready, not time or the controller.
    src = c.change(src,'#define HAL_UART_GetState(u) ((u)->busy)',r'''#define HAL_UART_GetState(u) ((u)->busy || (strstr(scenario,"_busy83") && step>=3180 && step<3330))''')
    anchor='        #include "step.inc"'
    src=c.change(src,anchor,'''        if (step==1698 && strstr(scenario,"_first83"))
            feed("P,5,320,DUT");
''' + anchor)
    host.write_text(src)
    old.compile_pair(w)


def trace(client, lines):
    name = client.case.name
    end = client.states[-1][1]
    expected = end['reason']=='rx_update'
    rows = [s.split(' ',2) for s in lines if s.startswith('USB83 ')]
    sends = [int(s.split()[1]) for s in lines if s.startswith('SEND83 ')]
    assert not any('RX_UPDATE,' in s for s in lines if s.startswith('RX '))
    assert len(rows)==int(expected and '_failall' not in name), (name, rows, sends)
    assert len(sends)==int(expected)*(2 if '_fail' in name else 1), (name,sends)
    result = dict(mode=client.mode,case=name,reason=end['reason'],reports=end['updates'],
                  tries=len(sends),usb_lines=len(rows),zero_ms=prev.outputs(lines)[-1][0],
                  send_ms=sends[0] if sends else '',usb_line='')
    if expected:
        assert sends[0] >= result['zero_ms']
        assert any(l.startswith('ENC83 ') and int(l.split()[1])>sends[-1] for l in lines)
    if rows:
        _,done,record = rows[0]
        assert int(done)>sends[-1]
        fields = dict(pair.split('=') for pair in record.split(',')[1:])
        assert record.startswith('RX_UPDATE,')
        assert int(fields['reports']) == end['updates']
        abort, = [s for s in lines if s.startswith('RX ') and 'DUTY_ABORT,' in s]
        assert 'arm='+fields['arm']+',' in abort and 't_ms='+fields['t_ms'] in abort
        result['usb_line']=record
        if '_busy83' in name:
            assert sends[0]>=3330 and result['zero_ms']==3198
    return result



def fields(row):
    return dict(kv.split('=') for kv in row['usb_line'].split(',')[1:])


def checks83(src,out):
    rows = []
    run = Client.run

    def capture(self, w):
        lines = run(self,w)
        rows.append(trace(self,lines))
        return lines

    with TemporaryDirectory() as tmp, patch.object(Client,'run',capture):
        w = Path(tmp)
        with patch.object(real,'candidate',return_value=src):
            real.setup(w)
        usb_monitor(w)
        compared = []
        with (real.HERE/'replay82.csv').open() as f:
            for case in csv.DictReader(f):
                trial = int(case['run'])
                parsed,queued = int(case['parsed_bytes']),int(case['queued_bytes'])
                late = case['tail_stalled']=='True'
                info = real.check(w,trial,43 if trial==1 else 13,int(case['update_ms']),
                                  parsed+queued,late,bool(queued))
                compared.append(info)
                data = fields(rows[-1])
                if not info['reason']:
                    assert not data
                    continue
                assert data['why'] == ('timeout' if late else 'queued' if queued else 'short')
                assert int(data['len'])==parsed and int(data['queued'])==queued
                assert int(data['age_ms']) == (6 if late else 0)
                assert int(data['held']) == int(late)
                assert bool(int(data['waiting'])) == late
        test.table(out,'replay82',compared)
        assert len(rows)==20 and (real.HERE/'replay82.csv').read_bytes()==(out/'replay82.csv').read_bytes()
        print('20 real-trace replay cases, all counters, outcomes and stop ticks unchanged')

    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        verify_faults(w,src,out,capture,rows)
        for suffix,expected in [('one','rx_update'),('limit','')]:
            name='period_1008_d24_'+suffix
            cl=Client(legacy.Case(name,320,chunk=64,phase='ABORTED' if expected else 'PASS'),'P')
            lines=cl.run(w)
            old.confirmed(cl,lines,expected)
            assert not any('USB83' in line or 'SEND83' in line for line in lines)
        print('2 diagnostics-disabled cases verified')


def verify_faults(w,src,out,capture,rows):
    with patch.object(Client,'run',capture):
        prev.fixture(w,src)
        prev.instrument(w)
        usb_monitor(w)
        prev.fault_runs(w,w)
        assert (w/'faults81.csv').read_bytes()==(prev.OUT/'installed/faults81.csv').read_bytes()
        why = {'wrong':'prefix','one':'short','badseq':'prefix','break':'prefix',
               'twice':'repeat','tail':'timeout','late':'timeout'}
        for row in rows[20:]:
            action = row['case'].split('_')[-1]
            data = fields(row)
            assert data.get('why') == why.get(action), row
            if action=='twice':
                assert data['held']=='1' and data['waiting']=='0'
            if action=='break':
                assert int(data['waiting']) and data['age_ms']=='1'
        for action in ('busy83','failonce','failall'):
            name='period_1008_d24_one_'+action
            cl=Client(legacy.Case(name,320,chunk=64,phase='ABORTED'),'P')
            writes=old.confirmed(cl,cl.run(w),'rx_update')
            assert writes[-1]==(3198,0,0)
            if action!='failall':
                assert rows[-1]['usb_line']==next(r['usb_line'] for r in rows
                   if r['case']=='period_1008_d24_one' and r['mode']=='P')
        cl=Client(legacy.Case('period_1008_d0_first83',320,chunk=64,phase='ABORTED'),'P')
        writes=old.confirmed(cl,cl.run(w),'rx_update')
        assert writes[-1]==(1698,0,0) and rows[-1]['reports']==0
        assert fields(rows[-1])['why']=='first'
        test.table(out,'usb83',rows)
        assert len(rows)==50
        print('50 USB checks including busy, retry, two failures and first correction')
        # The same control program must work with USB diagnostics compiled out.
        header=w/'main.h'
        header.write_text(c.change(header.read_text(),'#define TMR_LINK_DIAGNOSTICS_ENABLED  1U',
                                   '#define TMR_LINK_DIAGNOSTICS_ENABLED  0U'))
        old.compile_pair(w)


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser()
    parser.add_argument('--installed',action='store_true')
    args=parser.parse_args()
    src=sources(args.installed)
    out=OUT/'installed' if args.installed else OUT
    out.mkdir(exist_ok=True,parents=True)
    checks83(src,out)
    regression(src,out)
    (out/'expected.json').write_text(json.dumps(prev.digests(src),indent=2)+'\n')


if __name__=='__main__':
    main()
