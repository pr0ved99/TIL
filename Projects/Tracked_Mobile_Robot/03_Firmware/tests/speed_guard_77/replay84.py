"""SENSOR-LINK-84. PC-only timing experiment with the captured encoder deltas."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check83 as diag
from check83 import prev, old, c, test, legacy, Client

OUT = diag.OUT.with_name('2026-12-17_sensor_link_84')


def measured():
    text = (OUT/'forward_usb.txt').read_text()
    trace, = re.findall(r' RX_UPDATE,([^\n]+)', text)
    info = dict(kv.split('=') for kv in trace.split(','))
    assert info == dict(arm='1615676015',t_ms='66932',reports='15',why='queued',
                        len='41',queued='1',age_ms='0',held='0',waiting='0')
    samples = []
    for line in text.splitlines():
        m = re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)',line)
        if not m or m[1][11:23] < '19:24:54.000':
            continue
        seq,t,l,r = map(int,m.groups()[1:])
        if 645 <= seq <= 670:
            samples.append((seq,t,l,r,m[1][11:23]))
    assert [s[0] for s in samples] == list(range(645,671))
    rows = []
    for a,b in zip(samples,samples[1:]):
        assert b[1]-a[1] == 100
        dl,dr = a[2]-b[2],b[3]-a[3]
        rows.append(dict(seq=b[0],stm_ms=b[1],pc=b[4],left_delta=dl,right_delta=dr,
                         left_cps=dl*10,right_cps=dr*10))
    assert rows[19]['stm_ms']==int(info['t_ms'])
    assert (rows[19]['left_cps'],rows[19]['right_cps'])==(340,310)
    assert all(r['left_delta']==r['right_delta']==0 for r in [rows[0],*rows[21:]])
    assert all(sum(r[k] for r in rows)==v for k,v in [('left_delta',624),('right_delta',572)])
    test.table(OUT,'intervals',rows)
    # Only the 19 bins up to the abort tick are inputs. The non-abort cases
    # use replay80's synthetic 320 / 270 CPS continuation after this tick.
    base=samples[1]
    return [(base[2]-s[2],s[3]-base[3]) for s in samples[2:21]]


def setup(w,src,points):
    with patch.object(prev.replay,'motion',return_value=points):
        prev.fixture(w,src)
    esp=w/'esp.c'
    esp.write_text(c.change(esp.read_text(),'s_wifi_uart_next_seq = 1135672545U;',
                           's_wifi_uart_next_seq = 1615676014U;'))
    host=w/'stm.c'
    anchor='        unsigned take=available(&to_stm);'
    raw=c.change(host.read_text(),anchor,anchor+r'''
        /* At the same update, deliver 42 bytes total. On the queued
           path only, the last byte arrives between drain and poll. */
        if (step>=3195U && step<=3199U) {
            assert(to_stm.length && to_stm.since==3172U);
            unsigned ready=step==3199U ? to_stm.length :
                            (42000U-(3198U-step)*11520U)/1000U;
            if (step==3198U && strstr(scenario,"_irq")) --ready;
            assert(ready>=to_stm.offset && ready<=to_stm.length);
            take=ready-to_stm.offset;
        }''')
    host.write_text(raw+r'''
void deliver84(void) {
    if (step!=3198U) return;
    if (strstr(scenario,"_irq")) {
        assert(to_stm.offset==41U);
        *rx=(uint8_t)to_stm.data[to_stm.offset++];
        HAL_UART_RxCpltCallback(&huart1);
    }
    printf("EDGE84 %u %u %u\n", (unsigned)s_line_len,
           (unsigned)ring_buffer_available(&s_rx_rb), (unsigned)reports69);
}
''')
    protocol=w/'uart_mvp_protocol.c'
    anchor='    preview_poll();'
    protocol.write_text(c.change(protocol.read_text(),anchor,
                                 '    extern void deliver84(void);\n    deliver84();\n'+anchor))
    diag.usb_monitor(w)


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    points=measured()
    assert len(points)==19
    rows=[]
    with TemporaryDirectory() as folder:
        w=Path(folder)
        setup(w,diag.sources(True),points)
        for queued in (True,False):
            name='period_1008_d22'+('_irq' if queued else '_drained')
            client=Client(legacy.Case(name,320,chunk=64,phase='ABORTED' if queued else 'PASS'),'P')
            lines=client.run(w)
            writes=old.confirmed(client,lines,'rx_update' if queued else '')
            assert 3172 in old.times(lines,'DUTY_KEEP,')
            assert f'EDGE84 {42-int(queued)} {int(queued)} 15' in lines
            row=diag.trace(client,lines)
            if queued:
                fields=diag.fields(row)
                assert writes[-1]==(3198,0,0) and row['reports']==15
                assert fields['why']=='queued' and fields['len']=='41' and fields['queued']=='1'
                assert fields['age_ms']==fields['held']==fields['waiting']=='0'
            else:
                assert not row['usb_line'] and row['reports']==47
                assert prev.drive(lines,15)[2:4]==prev.drive(lines,16)[2:4]
                assert not any(t==3198 for t,_,_ in writes)
            rows.append(row)
            print(row)
    test.table(OUT,'replay84',rows)


if __name__=='__main__':
    main()
