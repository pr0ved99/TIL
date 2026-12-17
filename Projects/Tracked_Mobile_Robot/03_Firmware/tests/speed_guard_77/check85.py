"""SENSOR-LINK-85. Native PC mocks only. No board, serial or network access."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check83 as diag
import replay84 as capture
from check83 import prev, old, legacy, Client, test, c, STM, ESP, HDR, HEADER, MAIN

OUT = diag.OUT.with_name('2026-12-17_sensor_link_85')
EDITS = [
    (1333, 1333, '''/* Only an unread byte may request one more pass. Never renew a lease here. */
static bool check_keep85(uint32_t now, uint32_t age, const char *block, bool *retry_rx)
{
    unsigned queued = ring_buffer_available(&s_rx_rb);
    if (block) return rx_abort83(now, block, queued, age);
    if (queued && retry_rx) {
        *retry_rx = true;
        return false;
    }
    const char *why = keep_block83(queued);
    if (why) return rx_abort83(now, why, queued, age);
    return true;
}

static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now, bool *retry_rx)'''),
    (1346, 1348, '''                const char *block = age > 5U ? "timeout" : NULL;
                if (!check_keep85(now, age, block, retry_rx)) return false;'''),
    (1364, 1370, '''            const char *block = !update ? "no_update" :
                                !reports69 ? "first" :
                                mode70 == MODE70_OFF ? "off" :
                                speed.held ? "repeat" :
                                age > 5U ? "old_sample" : NULL;
            if (!check_keep85(now, age, block, retry_rx)) return false;'''),
    (1502, 1502, 'static void preview_poll(bool *retry_rx)'),
    (1523, 1523, '        if (!apply68(next, proposed, now, retry_rx)) return;'),
    (1969, 1973, '''static uint32_t process_rx85(uint32_t budget){
    uint8_t byte;'''),
    (2048, 2055, '''    return budget;
}

void uart_mvp_process(void){
    uart_tx_poll();
#if TMR_DUTY_BENCH_ENABLED
    uint32_t budget = UART_RX_POLL_BYTE_BUDGET;
    for (unsigned pass = 0; pass < 2U; ++pass) {
        budget = process_rx85(budget);
        bool retry_rx = false;
        preview_poll(pass == 0U && budget ? &retry_rx : NULL);
        if (!retry_rx) break;
    }
#else
    (void)process_rx85(UART_RX_POLL_BYTE_BUDGET);
#endif
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    delayed_disarm_ack_poll();
#endif'''),
]


def sources(installed=False):
    if installed:
        src = {p: p.read_text() for p in (STM, ESP, HDR, HEADER, MAIN)}
        expected = json.loads((OUT/'expected.json').read_text())
        # Allow only the extra blank line before process_rx85 returns.
        # Compile the saved text, never the whitespace-normalized comparison.
        if prev.digests(src) != expected:
            anchor = '    }\n\n    return budget;\n}\n\nvoid uart_mvp_process(void){'
            reviewed = src[STM].replace(anchor, anchor.replace('}\n\n    return', '}\n    return'), 1)
            assert prev.digests({**src, STM: reviewed}) == expected, 'Check saved files'
        return src
    src = diag.sources(True)
    lines = src[STM].splitlines()
    for start, end, replacement in reversed(EDITS):
        lines[start-1:end] = replacement.splitlines()
    src[STM] = '\n'.join(lines) + '\n'
    return src

POLL = '        preview_poll(pass == 0U && budget ? &retry_rx : NULL);'


def instrument85(w, src, points):
    # Keep the 84 replay schedule. Its simulated IRQ happens once per tick.
    change = c.change

    def hook(raw, before, after):
        if before == '    preview_poll();':
            before = POLL
            after = '''        extern void deliver84(void);
        extern void edge85(unsigned pass, unsigned bytes);
        if (!pass) deliver84();
        edge85(pass, budget);
''' + POLL
        return change(raw, before, after)

    with patch.object(c, 'change', hook), patch.object(old, 'compile_pair'):
        capture.setup(w, src, points)
    h = w/'stm.c'
    raw = change(h.read_text(), '        *rx=(uint8_t)to_stm.data[to_stm.offset++];\n        HAL_UART_RxCpltCallback(&huart1);\n    }\n    printf("EDGE84', r'''        *rx=(uint8_t)to_stm.data[to_stm.offset++];
        if (strstr(scenario,"_wrong")) *rx='X';
        if (strstr(scenario,"_can")) *rx=0x18U;
        HAL_UART_RxCpltCallback(&huart1);
    }
    printf("EDGE84''')
    # Move the last received byte across every incomplete prefix of this KEEP.
    raw = change(raw, '''            unsigned ready=step==3199U ? to_stm.length :
                            (42000U-(3198U-step)*11520U)/1000U;''', r'''            const char *cut=strstr(scenario,"_cut");
            int at=cut ? atoi(cut+4) : 42;
            assert(at>0 && (unsigned)at<to_stm.length && to_stm.length==48U);
            int arrived=1000*at+((int)step-3198)*11520;
            unsigned ready=step==3199U ? to_stm.length :
                           (arrived>0 ? (unsigned)arrived/1000U : 0U);''')
    raw = change(raw,'        assert(to_stm.offset==41U);',r'''        const char *cut=strstr(scenario,"_cut");
        assert(to_stm.offset+1U==(cut ? (unsigned)atoi(cut+4) : 42U));''')
    raw = change(raw, '        #include "step.inc"',r'''
        #include "step.inc"
        if (step==3098U || step==3198U || step==3298U || (step>=3199U && step<=3204U))
            printf("SAMPLE81 %u %u %u %u %u %ld %ld %d %d %u %u\n",step,
                   (unsigned)preview.seq,(unsigned)s_last_cmd_ms,
                   (unsigned)speed.waiting_keep,(unsigned)speed.held,
                   (long)speed.ctl.integral[0],(long)speed.ctl.integral[1],
                   speed.loop.result.pm[0],speed.loop.result.pm[1],
                   (unsigned)speed.loop.window_ms,(unsigned)reports69);''')
    anchor = '            take=ready-to_stm.offset;\n        }'
    raw = change(raw, anchor, anchor + r'''
        if (step==3199U && strstr(scenario,"_split")) take=0;
        if (step>=3199U && step<=3204U && strstr(scenario,"_late")) take=0;
        if (step>=3199U && step<3203U && strstr(scenario,"_limit")) take=0;''')
    raw = change(raw, 'if (step>=3195U && step<=3199U) {',
                 'if (step>=3195U && step<=3199U && !(step==3199U && strstr(scenario,"_whole"))) {')
    h.write_text(raw + r'''
void edge85(unsigned pass, unsigned bytes) {
    if (step==3199U && !pass && strstr(scenario,"_split")) {
        assert(speed.waiting_keep && to_stm.offset==42U);
        while (to_stm.offset<to_stm.length) {
            *rx=(uint8_t)to_stm.data[to_stm.offset++];
            HAL_UART_RxCpltCallback(&huart1);
        }
        to_stm.length=0;
        to_stm.offset=0;
    }
    if (step!=3198U) return;
    if (!pass) {
        if (strstr(scenario,"_whole")) {
            while (to_stm.offset<to_stm.length) {
                *rx=(uint8_t)to_stm.data[to_stm.offset++];
                HAL_UART_RxCpltCallback(&huart1);
            }
            to_stm.length=0;
            to_stm.offset=0;
        }
        if (strstr(scenario,"_estop")) estop=1;
        if (strstr(scenario,"_uart")) uart_mvp_on_uart_error(&huart1);
        if (strstr(scenario,"_expiry")) s_last_cmd_ms=HAL_GetTick()-300U;
        if (strstr(scenario,"_flood")) for (unsigned i=0; i<80U; ++i) feed("1");
    }
    if (pass && strstr(scenario,"_repeat")) feed("1");
    printf("EDGE85 %u %u %u %u %u\n",pass,bytes,(unsigned)s_line_len,
           (unsigned)ring_buffer_available(&s_rx_rb),(unsigned)reports69);
}
''')
    old.compile_pair(w)


def replay82(src, out):
    """Compare the same KEEP split before and after the two captured edges."""
    other = diag.real
    change = c.change

    def hook(raw, before, after):
        if before == '    preview_poll();':
            before = POLL
            after = '''        extern void deliver82(void);
        if (!pass) deliver82();
''' + POLL
        return change(raw, before, after)

    rows = []
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        with patch.object(c, 'change', hook), patch.object(other, 'candidate', return_value=src):
            other.setup(w)
        for run, n, edge in [(1, 43, 5998), (2, 13, 2998)]:
            for prefix in (0, 1, 2, 11, 23, 34, 46, 12):
                rows.append(other.check(w, run, n, edge, prefix, False))
            rows.append(other.check(w, run, n, edge, 11, True))
            control = None
            for irq in (False, True):
                name = f'period_1008_r{run}_b12' + ('_queue' if irq else '')
                ctl = Client(legacy.Case(name, 320, chunk=64), 'P')
                lines = ctl.run(w)
                writes = old.confirmed(ctl, lines)
                states = {int(x[1]):tuple(map(int,x[2:])) for x in map(str.split,lines)
                          if x[0]=='STATE82'}
                count, partial, queued, waiting, held = states[edge]
                assert (count, partial, queued, held) == (n+1, 12, 0, 1) and waiting
                assert not states[edge+5][3]
                if not irq:
                    control = writes
                    continue
                assert writes == control
                assert not any(t == edge for t, _, _ in writes)
                rows.append(dict(run=run,update_ms=edge,tx_ms=5972 if run==1 else 2932,
                                 parsed_bytes=11,queued_bytes=1,tail_stalled=False,held=True,
                                 phase='PASS',reason='',reports=47,pwm_zero_ms=writes[-1][0],
                                 final_zero=True))
    test.table(out, 'replay82_at85', rows)
    print('82 two traces x ten timings verified')


def sweep85(w, out):
    rows = []
    for mode in ('P', 'PI'):
        for n in range(1,48):
            name = f'period_1008_d22_irq_cut{n}'
            phase = 'ABORTED' if n==1 else 'PASS'
            ctl = Client(legacy.Case(name, 320, chunk=64, phase=phase), mode)
            lines = ctl.run(w)
            writes = old.confirmed(ctl, lines, 'rx_update' if n==1 else '')
            assert f'EDGE84 {n-1} 1 15' in lines
            e1, e2 = [tuple(map(int, l.split()[1:])) for l in lines if l.startswith('EDGE85 ')]
            assert e1 == (0,e1[1],n-1,1,15) and e2 == (1,e1[1]-1,n,0,15)
            result = diag.trace(ctl,lines)
            if n == 1:
                assert diag.fields(result)['why'] == 'short' and writes[-1] == (3198,0,0)
            else:
                assert not result['usb_line'] and writes[-1] == (6338,0,0)
                states = prev.samples(lines)
                assert states[3098][:2] == states[3198][:2] and states[3198][2]
                assert states[3098][4:8] == states[3198][4:8] and not states[3199][2]
                assert not any(t==3198 for t,_,_ in writes)
            rows.append(dict(mode=mode,parsed=n-1,queued=1,after=n,phase=phase,
                             reports=result['reports'],zero_ms=result['zero_ms'],
                             usb_why='short' if n==1 else ''))
    test.table(out, 'cuts85', rows)
    print('94 byte alignments checked')


def replay84(src, out):
    # Recorded deltas end at the abort. Do not rewrite the 84 evidence.
    with patch.object(test, 'table', return_value=None):
        points = capture.measured()
    assert len(points) == 19
    rows = []
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        instrument85(w, src, points)
        for mode in ('P', 'PI'):
            for kind in ('drained', 'irq', 'irq_split', 'irq_whole', 'irq_limit',
                         'irq_wrong', 'irq_can', 'irq_estop', 'irq_uart', 'irq_expiry',
                         'irq_flood', 'irq_repeat', 'irq_late'):
                action = kind.removeprefix('irq_')
                ok = action in ('drained', 'irq', 'limit', 'split', 'whole')
                phase = 'PASS' if ok else 'UNCONFIRMED' if action == 'estop' else 'ABORTED'
                name = 'period_1008_d22_' + kind
                ctl = Client(legacy.Case(name, 320, chunk=64, phase=phase), mode)
                lines = ctl.run(w)
                end = ctl.states[-1][1]
                writes = prev.outputs(lines)
                assert 3172 in old.times(lines, 'DUTY_KEEP,')
                queued = int(kind != 'drained')
                assert f'EDGE84 {42-queued} {queued} 15' in lines
                edges = [tuple(map(int, l.split()[1:])) for l in lines if l.startswith('EDGE85 ')]
                # Pass, budget left, bytes parsed, unread, reports before decision.
                assert len(edges) == (1 if action in ('drained','estop','uart','expiry') else 2)
                assert all(x[0] == i and x[-1] == 15 for i, x in enumerate(edges))
                assert edges[0][1:3] == (52+queued,42-queued)
                if len(edges) == 2:
                    assert edges[1][1] == max(0, edges[0][1]-edges[0][3])
                trace = diag.trace(ctl, lines)
                cause = diag.fields(trace)['why'] if trace['usb_line'] else ''
                samples = prev.samples(lines)
                a, b = samples[3098], samples[3198]
                assert end['phase'] == phase and writes[-1][1:] == (0, 0)
                if ok:
                    old.confirmed(ctl, lines)
                    assert writes[-1][0] == 6338
                    assert prev.drive(lines, 16)[:2] == (340, 310)
                    assert b[-1] == 16 and b[-2] == a[-2]+100
                    if action == 'whole':
                        assert edges[1][2:4] == (0,0) and b[0] == a[0]+1 and b[2:4] == (0,0)
                        assert [p[1:] for p in writes if p[0]==3198] == [b[6:8]]
                        if mode == 'PI':
                            assert b[4:6] == (-2000000,4000000)
                    else:
                        assert edges[-1][2:4] == (42,0)
                        assert a[:2] == b[:2] and b[2:4] == (a[0]+1,1)
                        assert a[4:8] == b[4:8]  # integrator and applied pair
                        assert prev.drive(lines, 15)[2:4] == prev.drive(lines, 16)[2:4]
                        assert not any(t == 3198 for t, _, _ in writes)
                        done = 3203 if action == 'limit' else 3199
                        assert samples[done-1][2] == b[2] and samples[done][2] == 0
                        if kind == 'drained':
                            control = writes
                        else:
                            assert writes == control
                else:
                    assert end['index'] == 1 and end['updates'] == 15 + int(action == 'late')
                    assert writes[-1][0] == (3204 if action == 'late' else 3198)
                    assert not any(t >= 3198 and (l or r) for t,l,r in writes)
                    expected = dict(wrong='prefix', flood='queued', repeat='queued', late='timeout')
                    assert cause == expected.get(action, '')
                    assert end['reason'] == ('rx_update' if cause else 'bad_tel')
                    if action == 'flood':
                        assert edges[-1][1:4] == (0,94,28)
                    if action == 'late':
                        assert samples[3203][:2] == a[:2] and samples[3203][2]
                        assert diag.fields(trace)['age_ms'] == '6'
                rows.append(dict(mode=mode,case=kind,passes=len(edges),
                                 parsed_first=edges[0][2],queued_first=edges[0][3],
                                 parsed_last=edges[-1][2],queued_last=edges[-1][3],
                                 bytes_used=64-edges[-1][1],phase=phase,
                                 reports=end['updates'],reason=end['reason'],usb_why=cause,
                                 zero_ms=writes[-1][0],pwm15=a[6:8],pwm16=b[6:8] if b[-1]==16 else '',
                                 integral15=a[4:6],integral16=b[4:6] if b[-1]==16 else ''))
        sweep85(w, out)
    test.table(out, 'replay84_at85', rows)
    print('84 P and PI: 26 timing and fault cases verified')


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser()
    parser.add_argument('--installed', action='store_true')
    args = parser.parse_args()
    src = sources(args.installed)
    out = OUT/'installed' if args.installed else OUT
    out.mkdir(exist_ok=True, parents=True)
    replay84(src, out)
    replay82(src, out)
    diag.regression(src, out)
    if args.installed:
        for p in OUT.glob('*.csv'):
            assert p.read_bytes() == (out/p.name).read_bytes(), p.name
    (out/'expected.json').write_text(json.dumps(prev.digests(src), indent=2)+'\n')
    print('Host only. 1899 regression cases, 20 from 82 and 26 from 84 and 94 byte alignments.', out)


if __name__ == '__main__':
    main()
