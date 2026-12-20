"""Read the Markdown blocks or user-saved sources. Host-only checks in a disposable directory."""
import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'ground_output_125'))
import check125 as prev
from check125 import test
from forward_pair import ForwardPI
from ground119 import recover, metrics


def sources(saved=False):
    files = prev.sources(False)
    names = {}
    for line in (HERE/'sources.txt').read_text().splitlines():
        before, after, path = line.split()
        old = files[FW/path]
        assert hashlib.sha256(old.encode()).hexdigest() == before, path
        names[path] = (after, old.splitlines(True))
    blocks = (HERE/'README.md').read_text().split('\n### ')[1:]
    assert len(blocks) == 22
    last = {}
    for block in blocks:
        m = re.match(r'\[(\d+)(?:~(\d+))?행\]\(../../([^#]+)#L(\d+)\) 교체', block)
        assert m and m[1] == m[4], block[:70]
        path, lo, hi = m[3], int(m[1]), int(m[2] or m[1])
        lines = names[path][1]
        assert 0 < lo <= hi < last.get(path,len(lines)+1)
        last[path] = lo
        code, = re.findall(r'```c\n(.*?)```', block, re.S)
        lines[lo-1:hi] = code.splitlines(True)
    for path,(digest,lines) in names.items():
        text = ''.join(lines)
        assert hashlib.sha256(text.encode()).hexdigest() == digest, path
        files[FW/path] = text
    if saved:
        for path, text in files.items():
            assert path.read_bytes() == text.encode(), f'check saved edits in {path}'
    return files


def build(w, edits):
    files = test.installed()
    files.update(edits)
    native = subprocess.run

    def host(args, *rest, **kwargs):
        controller = FW/'stm32_uart_mvp/Core/Src/speed_controller.c'
        if controller in args:
            for path,source in edits.items():
                if path.name in ('duty_trial.h','uart_frame_parser.c','speed_controller.c','speed_controller.h'):
                    (w/path.name).write_text(source)
            prev.instrument(w)
            for name in ('esp.c','stm.c','step.inc','lanes69.inc'):
                path = w/name
                s = prev.rename_reference(path.read_text())
                if name == 'stm.c':
                    s = test.base.c.change(s, 'if (CASE("equal") || CASE("last_equal")) l=r=age/2U;',
                        '''if (CASE("equal") || CASE("last_equal")) l=r=age/2U;
            if (CASE("match400")) l=r=age*2U/5U;
            if (CASE("low400")) l=r=age*18U/100U;''')
                if name == 'lanes69.inc':
                    change = test.base.c.change
                    s = change(s, '        if (strstr(body,"DUTY_START,")) {', """
        if (strstr(body,"DUTY_START,")) {
            if (CASE("swap_start")) mutate(body,"G,2,400,","G,2,500,");""")
                    s = change(s, '            ++keep_count;', """
            ++keep_count;
            if (step > 1800 && CASE("swap_keep")) mutate(body,"G,2,400,","G,2,500,");""")
                    s = change(s, '        if (drive && CASE("mode_drive"))', """
        if (drive && CASE("swap_report")) mutate(uart,"G,2,400,","G,2,500,");
        if (drive && CASE("mode_drive"))""")
                path.write_text(s)
            args = [w/controller.name if p == controller else p for p in args]
        return native(args,*rest,**kwargs)

    with patch.object(subprocess,'run',host):
        page = test.base.prev.build(w,files)
    assert 'SENSOR-LINK 130' in page and "connect-src 'none'" in page and 'WebSocket(' not in page
    for path,source in edits.items():
        if path.name != 'wifi_link_main.c':
            assert (w/path.name).read_text() == source
    return page


class Ground400(test.Ground):
    def message(self,t,x):
        return super().message(t,x).replace('cps=500,','cps=400,')


def additional(w,name,phase,reason=None,chunk=64):
    client = Ground400(test.Case(name,500,phase=phase,chunk=chunk),test.MODE)
    lines = client.run(w)
    state = client.states[-1][1]
    writes = test.base.test.outputs(lines)
    assert state['phase'] == phase and state['goal'] == 400, (name,state)
    assert not reason or state['reason'] == reason, (name,state)
    if name == 'swap_start':
        assert not writes
    if writes:
        assert writes[0][1:] == (90,90) and writes[-1][1:] == (0,0)
        assert all(0 < a <= 100 and 0 < b <= 100 for _,a,b in writes[:-1])
    assert phase == 'UNCONFIRMED' or (state['fresh'] and
           not any(state[k] for k in ('left','right','lc','rc')))
    if phase == 'PASS':
        ticks = [int(s.split('t_ms=')[1]) for s in lines if s.startswith('RX ') and 'DUTY_POINT,' in s]
        assert len(ticks) == 2 and (ticks[1]-ticks[0]) % 2**32 == 2000
        assert state['index'] == 2 and state['updates'] == 17
        rows = {r[0]:r for _,s in client.states for r in s.get('g',[])[2:]}
        assert len(rows) == 17
        pi = ForwardPI()
        for ms,_,l,r,lp,rp in rows.values():
            pi.receive(ms,ms,(400,400))
            assert pi.update(ms,(l,r)) == (lp,rp)
        for side,col in [('capL',4),('capR',5)]:
            assert state[side] == sum(row[col]==100 for row in rows.values())
        if name=='match400':
            assert all(r[2:] == [400,400,79,79] for r in rows.values())
        if name=='low400':
            assert state['capL'] > 0 and state['capR'] > 0
    print(name,chunk,phase,state['reason'],state['updates'])


def main():
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saved',action='store_true')
    parser.add_argument('--browser',action='store_true')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        files = sources(args.saved)
        page = build(w,files)
        print('500 regression',len(test.check(w)))
        details = [prev.exercise(w,name) for name in (
            'early_ms','mid_ms','last_ms','last_equal','last_read','too_late','write_start',
            'write_change','legacy','bad_site','bad_arm','bad_field','bad_size')]
        print('500 diagnostics',len(details))
        for name in ('match400','low400','equal','steady','last_equal','tick_wrap','in_run_wrap'):
            additional(w,name,'PASS')
        for name,reason in [('fast','ground_speed'),('far','ground_distance'),('skew','ground_skew'),
                            ('no_right','no_start'),('stall','stopped'),('reverse','reverse'),
                            ('release','released'),('no_keep','ack_timeout'),('paused','hold_timeout'),
                            ('too_late','output'),('write_start','output')]:
            additional(w,name,'ABORTED',reason)
        additional(w,'estop_run','UNCONFIRMED')
        additional(w,'swap_start','ABORTED','stm_rejected')
        additional(w,'swap_keep','ABORTED','stm_rejected')
        additional(w,'swap_report','ABORTED','speed_tag')
        for v in ('399','401','450','0400','4000','-400','400,cps=500'):
            with patch.dict(test.BAD,{'bad_goal':('cps=500','cps='+v)}):
                test.case_result(w,'bad_goal','IDLE',client_cls=test.Invalid)
            print('rejected',v)
        if args.browser:
            from browser130 import check
            check(w,page)


if __name__ == '__main__':
    main()
