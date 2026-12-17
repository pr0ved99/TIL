"""Replay P encoder increments offline with two controlled timing variations.

Only the memory UART, host pump and virtual encoder are instrumented. The
real run does not identify the incoming UART frame or the delay.
"""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from check79 import (OUT, Client, build, c, compile_pair, confirmed, legacy,
                     schedule, source, test, times)

HERE = OUT.with_name('2026-12-17_sensor_link_80')


def motion():
    with (HERE/'intervals.csv').open() as f:
        samples = [s for s in csv.DictReader(f) if s['mode'] == 'P' and int(s['seq']) <= 2332]
    assert [int(x['seq']) for x in samples] == list(range(2314, 2333))
    values = []
    left = right = 0
    for s in samples:
        left += int(s['left_delta'])
        right += int(s['right_delta'])
        values.append((left, right))
    assert values[-1] == (617, 522)
    return values


def setup(w):
    arm = json.loads((HERE/'stop.json').read_text())['arm_seq']
    assert arm == 1135672546
    # Keep the printed width of the sequence numbers from the saved run.
    # At the first 100 ms boundary align with the first nonzero USB bin.
    # Beyond the last measured input use synthetic 320/270 CPS only.
    build(w, source(True))
    schedule(w)
    esp = w/'esp.c'
    raw = c.change(esp.read_text(),'    s_wifi_uart_next_seq = (uint32_t)(s_stm_startup.ping_seq + 1U);',
                 f'    s_wifi_uart_next_seq = {arm-1}U;')
    raw = c.change(raw,'    dp.sent_at = now;',r'''    if (dp.phase==DP_KEEP1)
        printf("TX_AGE %llu %llu %u %u\n",(unsigned long long)now,
            (unsigned long long)(now-dp.last_tel_at),dp.last_tel_tick,dp.corrections);
    dp.sent_at = now;''')
    esp.write_text(raw)
    h = w/'stm.c'
    raw = h.read_text()
    values = ','.join('{%d,%d}' % pair for pair in motion())
    key = '            if (CASE("change") && age>500) {'
    raw = c.change(raw,key,'''
            if (!strstr(scenario,"_flat")) {
                static const unsigned m[][2]={'''+values+'''};
                unsigned first= (98U+100U-first_on%100U)%100U;
                unsigned idx=age<first ? 0 : 1+(age-first)/100U;
                if (!idx) {
                    l=age*m[0][0]/first; r=age*m[0][1]/first;
                } else if (idx < 19) {
                    unsigned frac=(age-first)%100U;
                    l=m[idx-1][0]+(m[idx][0]-m[idx-1][0])*frac/100U;
                    r=m[idx-1][1]+(m[idx][1]-m[idx-1][1])*frac/100U;
                } else {
                    l=m[18][0]+(age-first-1800U)*32U/100U;
                    r=m[18][1]+(age-first-1800U)*27U/100U;
                }
            }
'''+key)
    anchor = '    q->length=n; q->offset=0; q->since=step; q->delay=delay;'
    raw = c.change(raw, anchor, anchor+'''
    if (q==&to_stm && step==3172U && strstr(bytes,"DUTY_KEEP,") && strstr(scenario,"_d"))
        q->delay=(unsigned)atoi(strstr(scenario,"_d")+2);''')
    anchor = '            if (sleep) bytes=0;'
    raw = c.change(raw,anchor,'''            if (strstr(scenario,"_w") && step>=3126 && step<=3202) {
                unsigned wake=(unsigned)atoi(strstr(scenario,"_w")+2);
                if (step<wake) sleep=true;
                else if (step==wake) sleep=false;
            }
'''+anchor)
    anchor = '        #include "step.inc"'
    raw = c.change(raw, anchor, anchor + r'''
        if (step == 3198U)
            printf("AT_UPDATE %u %u\n", (unsigned)s_line_len, (unsigned)ring_buffer_available(&s_rx_rb));
''')
    h.write_text(raw)
    compile_pair(w)


def check(w, fixed, kind, value):
    # Same polling clock throughout. d delays one frame, w resumes the ESP
    # receive loop at the given time with no added wire delay.
    name = f'period_1008_{kind}{value}' + ('_flat' if fixed else '')
    # At 115200 baud a KEEP frame needs five 1 ms simulation steps.
    # A wake needs one further step to finish parsing the queued report.
    first_send = 3172 if kind == 'd' else value+1
    arrival = first_send + (value if kind == 'd' else 0)
    pending = 0 < 3198-arrival < 5
    abort = pending and not fixed
    cli = Client(legacy.Case(name, 320, chunk=64, phase='ABORTED' if abort else 'PASS'), 'P')
    lines = cli.run(w)
    writes = confirmed(cli, lines, 'rx_update' if abort else '')
    end = cli.states[-1][1]
    sent, age, tick, reports = next(tuple(map(int, s.split()[1:])) for s in lines
                                   if s.startswith('TX_AGE ') and s.endswith(' 15'))
    assert sent in times(lines, 'DUTY_KEEP,')
    assert (sent, age, tick, reports) == (first_send, 40 if kind == 'd' else 0, 4100, 15)
    snapshot = next(s for s in lines if s.startswith('AT_UPDATE '))
    partial, queued = map(int, snapshot.split()[1:])
    assert bool(partial or queued) == pending, (name, partial, queued)
    assert partial + queued == ((3198-arrival)*11520//1000 if pending else 0)
    if abort:
        assert end['updates'] == 15 and end['index'] == 1
        assert writes[-2:] == [(3098,65,74), (3198,0,0)]
        assert any('DUTY_ABORT,' in l and 'code=15,sides=0,' in l for l in lines)
    elif not fixed:
        assert writes[15:17] == [(3098,65,74), (3198,70,80)]
    else:
        assert all(t != 3198 for t, _, _ in writes)
    return dict(input='synthetic' if fixed else 'encoder', wire_delay_ms=value if kind=='d' else 0,
                resume_ms=value if kind=='w' else '', keep_ms=sent, since_tel_processed_ms=age,
                update_ms=3198, partial=partial, queued=queued, phase=end['phase'],
                reason=end['reason'], reports=end['updates'], final_zero=True)


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    with TemporaryDirectory() as folder:
        work = Path(folder)
        setup(work)
        rows = [check(work, fixed, kind, v) for fixed in (False, True)
                for kind, values in [('d', [0, *range(21,27)]), ('w', range(3192,3198))]
                for v in values]
    assert sum(x['reason'] == 'rx_update' for x in rows) == 8
    test.table(HERE, 'replay', rows)
    print(len(rows), 'host cases verified including 8 expected rx_update stops')


if __name__ == '__main__':
    main()
