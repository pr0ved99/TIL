"""Replay two P 320 traces with a simulated UART. Host only, no device I/O."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from check81 import OUT, old, legacy, candidate, fixture, c, Client, test, drive

HERE = OUT.with_name('2026-12-17_sensor_link_82')


def series():
    with (HERE/'intervals.csv').open() as handle:
        rows = list(csv.DictReader(handle))
    for trial, first, last in ((1,273,319), (2,100,116)):
        points = []
        l = r = 0
        for row in rows:
            if int(row['run']) != trial or int(row['seq']) > last:
                continue
            assert int(row['seq']) == first + len(points)
            l += int(row['left_delta'])
            r += int(row['right_delta'])
            points.append((l,r))
        assert len(points) == last-first+1
        # The unobserved period after interruption uses synthetic 320/270 CPS.
        while len(points) < 50:
            l += 32
            r += 27
            points.append((l,r))
        yield '{'+','.join('{%d,%d}' % xy for xy in points)+'}'


def setup(w):
    fixture(w, candidate(True))
    esp = w/'esp.c'
    esp.write_text(c.change(esp.read_text(),'s_wifi_uart_next_seq = 1135672545U;',
                            's_wifi_uart_next_seq = 1615667822U;'))
    h = w/'stm.c'
    raw = h.read_text()
    a = raw.index('                static const unsigned m[][2]=')
    b = raw.index('                unsigned first=',a)
    raw = raw[:a] + '                static const unsigned measured[2][50][2]={' + ','.join(series()) + '''};
                const unsigned (*m)[2]=measured[strstr(scenario,"_r2") ? 1 : 0];
''' + raw[b:]
    raw = raw.replace('idx < 19','idx < 50').replace('m[18]', 'm[49]').replace('first-1800U','first-4900U')
    anchor = '        unsigned take=available(&to_stm);'
    raw = c.change(raw,anchor,anchor+r'''
        /* Shift the delivery of one simulated ESP KEEP. Vary its
           byte phase at 115200 8N1 without changing its content. */
        unsigned edge=strstr(scenario,"_r2") ? 2998U : 5998U;
        unsigned send=strstr(scenario,"_r2") ? 2932U : 5972U;
        unsigned prefix=(unsigned)atoi(strstr(scenario,"_b")+2);
        if (prefix && to_stm.length && to_stm.since==send) {
            int ready=(int)prefix*1000 + ((int)step-(int)edge)*11520;
            if (strstr(scenario,"_late") && step>edge)
                ready-=(int)(step-edge<6U ? step-edge : 6U)*11520;
            unsigned bytes=ready>0 ? (unsigned)ready/1000U : 0;
            if (bytes>to_stm.length) bytes=to_stm.length;
            assert(bytes>=to_stm.offset);
            take=bytes-to_stm.offset;
            if (step==edge)
                printf("EDGE82 %u %u %u %u\n",step,send,bytes,to_stm.length);
        }''')
    anchor = '        #include "step.inc"'
    raw = c.change(raw,anchor,anchor+r'''
        if (step>=edge && step<=edge+6U)
            printf("STATE82 %u %u %u %u %u %u\n",step,(unsigned)reports69,
                   (unsigned)s_line_len,(unsigned)ring_buffer_available(&s_rx_rb),
                   (unsigned)speed.waiting_keep,(unsigned)speed.held);''')
    # Schedule one ISR byte between draining RX and preview_poll only
    # in the temporary host copy. The controller and its checks stay intact.
    hook = '    preview_poll();'
    protocol = w/'uart_mvp_protocol.c'
    protocol.write_text(c.change(protocol.read_text(),hook,
                        '    extern void deliver82(void);\n    deliver82();\n'+hook))
    raw = c.change(raw, '            take=bytes-to_stm.offset;', '''
            take=bytes-to_stm.offset;
            if (step==edge && strstr(scenario,"_queue")) {
                assert(take>0);
                --take;
            }''')
    raw += r'''
void deliver82(void) {
    if (strstr(scenario,"_queue") && step==(strstr(scenario,"_r2") ? 2998U : 5998U)
        && to_stm.length && to_stm.offset==11U) {
        *rx=(uint8_t)to_stm.data[to_stm.offset++];
        HAL_UART_RxCpltCallback(&huart1);
    }
}
'''
    h.write_text(raw)
    old.compile_pair(w)


def check(w, run, n, edge, prefix, late, irq=False):
    name = f'period_1008_r{run}_b{prefix}' + ('_late' if late else '') + ('_queue' if irq else '')
    abort = prefix == 1 or late or irq
    client = Client(legacy.Case(name,320,chunk=64,phase='ABORTED' if abort else 'PASS'), 'P')
    lines = client.run(w)
    end = client.states[-1][1]
    writes = old.confirmed(client,lines,'rx_update' if abort else '')
    send = 5972 if run==1 else 2932
    assert send in old.times(lines,'DUTY_KEEP,')
    if prefix:
        snap, = (s.split() for s in lines if s.startswith('EDGE82 '))
        assert tuple(map(int,snap[1:4])) == (edge,send,prefix)
        assert int(snap[4]) > prefix
    states = {int(x[1]):tuple(map(int,x[2:])) for x in map(str.split,lines) if x[0]=='STATE82'}
    count, partial, queued, waiting, held = states[edge]
    assert (partial,queued)==(prefix-int(irq),int(irq)), (name, states)
    if abort:
        assert end['updates']==n+int(late) and end['index']==1
        assert writes[-1][0]==edge+6*int(late), (name,writes[-3:])
        assert any('DUTY_ABORT,' in l and 'code=15,sides=0,' in l for l in lines)
    if prefix>=2 and not irq:
        assert (count,held)==(n+1,1) and waiting
        assert not any(t==edge for t,_,_ in writes)
        assert drive(lines,n)[2:4]==drive(lines,n+1)[2:4]
        assert bool(states[edge+5][3])==late
    if prefix==0:
        if run == 1:
            assert drive(lines,43)[:4] == (330,280,69,74)
        assert (count,held,waiting)==(n+1,0,0)
        assert any(t==edge for t,_,_ in writes)
    return dict(run=run,update_ms=edge,tx_ms=send,parsed_bytes=partial,queued_bytes=queued,
                tail_stalled=late,held=bool(held),phase=end['phase'],reason=end['reason'],
                reports=end['updates'],pwm_zero_ms=writes[-1][0],final_zero=True)


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        setup(w)
        rows = [check(w,*trial,*case) for trial in [(1,43,5998),(2,13,2998)]
                for case in [(0,False),(1,False),(2,False),(11,False),(23,False),
                               (34,False),(46,False),(11,True),(12,False),(12,False,True)]]
    test.table(HERE, 'replay82', rows)
    print(len(rows), 'host cases verified,', sum(r['phase']=='ABORTED' for r in rows),
          'expected stops')


if __name__=='__main__':
    main()
