"""SENSOR-LINK-86. Run temporary native mocks only. No boards or network."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check85 as saved
from check85 import prev, old, legacy, diag, Client, c, test
OUT = saved.OUT.with_name('2026-12-17_sensor_link_86')


def points86():
    with (OUT/'intervals.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r['seq']) for r in rows[:42]]==list(range(1490,1532))
    assert all(int(r['dt_ms'])==100 for r in rows[:42])
    l = r = 0
    points = []
    for row in rows[:42]:
        l += int(row['left_delta'])
        r += int(row['right_delta'])
        points.append((l,r))
    assert (l,r)==(1405,1164)
    # Encoder USB bin 1532 straddles the abort (109 ms). Model the 43rd
    # 100 ms input from the last reported CPS, not the entire USB bin.
    points.append((l+31,r+32))
    return points


def setup(w,src):
    with patch.object(prev.replay,'motion', return_value=points86()):
        prev.fixture(w,src)
    esp = w/'esp.c'
    esp.write_text(c.change(esp.read_text(),'s_wifi_uart_next_seq = 1135672545U;',
                            's_wifi_uart_next_seq = 1615680110U;'))
    host = w/'stm.c'
    raw = host.read_text().replace('idx < 19', 'idx < 43').replace('m[18]', 'm[42]').replace('first-1800U','first-4200U')
    # Same simulated KEEP in each case. Total byte time is represented by
    # the mock, not a measurement of UART phases on the real MCU.
    anchor = '    q->length=n; q->offset=0; q->since=step; q->delay=delay;'
    raw=c.change(raw,anchor,anchor+r'''
    if (q==&to_stm && step==5572U && strstr(bytes,"DUTY_KEEP,")) {
        assert(n==48 && bytes[47]=='\n');
        q->delay=21U;
    }''')
    anchor='        unsigned take=available(&to_stm);'
    raw=c.change(raw,anchor,anchor+r'''
        if (step>=5594U && step<=5598U) {
            assert(to_stm.length==48 && to_stm.since==5572U);
            unsigned ready=step==5598U ? 48U : (48000U-(5598U-step)*11520U)/1000U;
            if (step==5598U) {
                if (strstr(scenario,"_late") || strstr(scenario,"_one") ||
                    strstr(scenario,"_cancel")) --ready;
                if (strstr(scenario,"_two") || strstr(scenario,"_both")) ready-=2U;
            }
            assert(ready>=to_stm.offset);
            take=ready-to_stm.offset;
        }''')
    host.write_text(raw+r'''
static void byte86(void) {
    assert(to_stm.length==48 && to_stm.offset<48U);
    *rx=(uint8_t)to_stm.data[to_stm.offset++];
    if (strstr(scenario,"_cancel")) *rx=0x18;
    HAL_UART_RxCpltCallback(&huart1);
    if (to_stm.offset==to_stm.length) to_stm.length=to_stm.offset=0;
}
void deliver86(unsigned pass,unsigned budget) {
    if (step!=5598U) return;
    if (!pass && strstr(scenario,"_both")) {byte86(); byte86();}
    if (strstr(scenario,"_two") || (!pass && (strstr(scenario,"_one") ||
        strstr(scenario,"_cancel")))) byte86();
    printf("EDGE86 %u %u %u %u %u\n",pass, budget, (unsigned)s_line_len,
           (unsigned)ring_buffer_available(&s_rx_rb), (unsigned)reports69);
}
''')
    protocol=w/'uart_mvp_protocol.c'
    protocol.write_text(c.change(protocol.read_text(),saved.POLL,
                                 '''        extern void deliver86(unsigned, unsigned);
        deliver86(pass,budget);
''' + saved.POLL))
    diag.usb_monitor(w)


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    hardware, = [l.split(' RX_UPDATE,',1)[-1] for l in (OUT/'forward_usb.txt').read_text().splitlines()
                 if ' RX_UPDATE,' in l]
    observed = dict(p.split('=') for p in hardware.split(','))
    assert observed['arm']=='1615680111' and observed.pop('t_ms')=='153632'
    assert 'PWM=0/0 CPS=310/320 rx_update' in (OUT/'browser.txt').read_text()
    rows = []
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        setup(w,saved.sources(True))
        for case in ('full','one','both','two','late','cancel'):
            phase = 'ABORTED' if case in ('two','cancel') else 'PASS'
            ctl = Client(legacy.Case('period_1008_'+case,320,chunk=64,phase=phase),'P')
            lines = ctl.run(w)
            end = ctl.states[-1][1]
            assert end['phase']==phase
            assert 'TX 5572 P,5,320,DUTY_KEEP,seq=1615680148,arm=1615680111' in lines
            edges = [tuple(map(int,l.split()[1:])) for l in lines if l.startswith('EDGE86 ')]
            assert all(e[0]==i and e[4]==39 for i,e in enumerate(edges))
            assert [e[2:4] for e in edges]=={
                'full':[(0,0)],'late':[(47,0)],'both':[(46,2),(0,0)],
                'one':[(47,1),(0,0)],'two':[(46,1),(47,1)],'cancel':[(47,1),(0,0)]
            }[case]
            rec = diag.trace(ctl,lines)
            writes = prev.outputs(lines)
            assert prev.drive(lines,39)[:4]==(300,290,72,73)
            if phase=='PASS':
                old.confirmed(ctl,lines)
                assert writes[-1]==(6338,0,0)
                pair = (72,73) if case=='late' else (71,70)
                assert prev.drive(lines,40)[:4]==(310,320,*pair)
                if case=='full':
                    control = writes
                if case in ('one','both'):
                    assert control==writes
            else:
                assert writes[-1]==(5598,0,0) and end['updates']==39
                assert not any(t>=5598 and (l or r) for t,l,r in writes)
                if case=='two':
                    assert end['reason']=='rx_update'
                    fields = diag.fields(rec)
                    assert fields.pop('t_ms')=='6600'
                    assert fields==observed and edges[-1][1]==53
                else:
                    assert end['reason']=='bad_tel'
            rows.append(dict(case=case,first_len=edges[0][2],first_queued=edges[0][3],
                             second_len=edges[1][2] if len(edges)>1 else '',
                             second_queued=edges[1][3] if len(edges)>1 else '',
                             bytes_left=edges[-1][1],result=phase,reports=end['updates'],
                             reason=end['reason'],zero_step=writes[-1][0],usb_record=rec['usb_line']))
            print(case,phase,end['updates'],end['reason'])
    test.table(OUT,'replay86',rows)


if __name__=='__main__':
    main()
