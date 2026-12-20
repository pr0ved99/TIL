"""Validate ground-only manual edits in a temporary native C harness. No device I/O."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'room02_pi_114'))
import check114 as host114
from check114 import Case, Client, base, installed

MODE = 'PI_GROUND'


def read_sources(guide):
    expected = {}
    text = {}
    for row in (HERE/'sources.txt').read_text().splitlines():
        before, after, name = row.split()
        expected[name] = after
        if guide:
            raw = subprocess.check_output(['git', 'show', '4aa589675cd1:./'+name], cwd=FW)
            assert hashlib.sha256(raw).hexdigest() == before, name
        else:
            raw = (FW/name).read_bytes()
        text[name] = raw.decode().splitlines(keepends=True)
    if guide:
        for block in (HERE/'README.md').read_text().split('\n### ')[1:]:
            match = re.search(r'\[(\d+)(?:~(\d+))?행\]\(../../([^#]+)#L(\d+)\) 교체', block)
            assert match and match[1] == match[4], block[:100]
            code, = re.findall(r'```c\n(.*?)```', block, re.S)
            text[match[3]][int(match[1])-1:int(match[2] or match[1])] = code.splitlines(keepends=True)
    result = {}
    for name, lines in text.items():
        code = ''.join(lines)
        raw = code.encode()
        if hashlib.sha256(raw).hexdigest() != expected[name]:
            # Allow a missing final LF in a hand-entered file. Test the actual bytes.
            assert not guide and not raw.endswith(b'\n'), name
            assert hashlib.sha256(raw + b'\n').hexdigest() == expected[name], name
            print('Missing final LF:', name, file=sys.stderr)
        result[FW/name] = code
    return result


def instrument(w):
    host114.instrument(w)
    change = base.c.change
    esp = w/'esp.c'
    s = esp.read_text()
    for before, after in [
        ('char state[448]', 'char state[512]'),
        ('max[]="BV,SELECT,b=', 'max[]="BV,GROUND2,b='),
        (',m=RESTART,d=R,lo=1,hi=100,step=1"', ',d=F,cps=500,start=90,ctl=PI_GROUND"'),
        ('msg.plan.direction==-1 && msg.plan.high==100','msg.plan.direction==1 && msg.plan.high==90'),
        ('"hi=100")[5]', '"start=90")[6]'),
    ]:
        s = change(s, before, after)
    # Serialize the real owner response again with a buffer one byte too short.
    s = change(s,'    strcpy(state,mock_ws_output);', """
    strcpy(state,mock_ws_output);
    if (preview_owner.finished && preview_owner.session==client->id && dp.corrections) {
        char short_buf[512];
        const size_t used = strlen(state);
        CHECK(pv_snapshot(client,short_buf,used) == -1);
        CHECK(pv_snapshot(client,short_buf,used+1) == (int)used);
        CHECK(!strcmp(short_buf,state));
    }""")
    esp.write_text(s)
    lane = w/'lanes69.inc'
    s = lane.read_text().replace('DUTY_LIFTED','DUTY_GROUND').replace('P,5,320,','G,2,500,')
    s = s.replace('reports69==47', 'reports69==17').replace(',47,DRIVE,',',17,DRIVE,')
    s = change(s, '        if (drive && CASE("mode_drive"))', '''
        if (strstr(uart,"type=DUTY_GROUND,") && CASE("select_lost")) uart[0]=0;
        if (drive && CASE("mode_drive"))''')
    lane.write_text(s)
    stm = w/'stm.c'
    stm.write_text(change(stm.read_text(), 'if (CASE("no_right")) r=0;', '''
            if (CASE("no_right")) { l=age/8U; r=0; }
            if (CASE("fast")) l=r=age;
            if (CASE("far")) l=r=age*60U/100U;
            if (CASE("skew")) { l=age/2U; r=age/4U; }
            if (CASE("skew_right")) { r=age/2U; l=age/4U; }
            if (CASE("equal")) l=r=age/2U;
            if (CASE("far_end")) l=r=(ms-preview.trial.phase_ms)*55U/100U;
            if (CASE("skew_end")) { l=age/2U; r=l-(ms-preview.trial.phase_ms)/20U; }
    '''))


def build(work, sources, old_esp=False):
    files = installed()
    files.update(sources)
    native_run = subprocess.run

    def host(args, *rest, **kwargs):
        controller = FW/'stm32_uart_mvp/Core/Src/speed_controller.c'
        if controller in args:
            # The historical 114/119 guide uses the controller API from its
            # own base revision. Keep it separate from later renamed sources.
            for path in (controller, controller.parents[1]/'Inc/speed_controller.h'):
                data = subprocess.check_output(
                    ['git','show','4aa589675cd1:./'+str(path.relative_to(FW))],cwd=FW)
                (work/path.name).write_bytes(data)
            args = [work/controller.name if p == controller else p for p in args]
            for path, source in sources.items():
                if path.name in ('uart_frame_parser.c', 'duty_trial.h'):
                    (work/path.name).write_text(source)
            (host114.instrument if old_esp else instrument)(work)
        return native_run(args, *rest, **kwargs)

    with patch.object(subprocess, 'run', host):
        page = base.prev.build(work, files)
    assert "connect-src 'none'" in page and 'WebSocket(' not in page and ('SENSOR-LINK 114' if old_esp else 'SENSOR-LINK 119') in page
    for path, source in sources.items():
        if path.name != 'wifi_link_main.c':
            assert (work/path.name).read_text() == source
    return page


class Ground(Client):
    def message(self, t, x):
        msg = super().message(t, x)
        return msg.replace('BV,SPEED5,','BV,GROUND2,')


def case_result(work, name, phase, why=None, sides=None, *, chunk=64, client_cls=Ground, mode=MODE):
    client = client_cls(Case(name,500,phase=phase,chunk=chunk),mode)
    lines = client.run(work)
    writes = base.test.outputs(lines)
    x = client.states[-1][1]
    assert all(0 <= v <= 100 for _,l,r in writes for v in (l,r))
    if writes:
        assert writes[0][1:] == (90,90) and writes[-1][1:] == (0,0)
        assert all(l and r for _,l,r in writes[:-1])
    if phase == 'IDLE':
        assert not writes and not next(json.loads(s[4:]) for s in lines if s.startswith('ACK '))['accepted']
    else:
        assert x['phase'] == phase and (why is None or x['reason'] == why), (name,x)
        assert sides is None or x['sides'] == sides, (name,x)
        if phase in ('PASS','ABORTED'):
            assert x['fresh'] and all(x[k] == 0 for k in ('left','right','lc','rc'))
    if why == 'stm_rejected' and name not in ('plain_keep','uart_run','estop_run'):
        assert not writes
    if phase == 'PASS':
        assert x['index'] == 2 and 0 < x['updates'] <= 17
        assert x['goal'] == 500 and x['ctl'] == MODE
        assert 1880 <= x['g'][-1][0] < 2000
        assert writes[-1][0]-writes[0][0] <= 2000
        if name == 'equal':
            assert x['updates'] == 17 and x['capL'] == x['capR'] == 0
            assert all(r[2:]==[500,500,90,90] for _,s in client.states for r in s.get('g',[])[2:])
    if phase == 'PASS' or name.endswith('_end'):
        stamp = [int(s.split('t_ms=')[1]) for s in lines if s.startswith('RX ') and
                 ('DUTY_POINT,' in s or 'DUTY_ABORT,' in s)]
        assert len(stamp)==2 and (stamp[1]-stamp[0]) % 2**32 == 2000, stamp
    if phase != 'IDLE':
        observer, = [json.loads(s[9:]) for s in lines if s.startswith('OBSERVER ')]
        assert 'g' not in observer
    return dict(test=name,chunk=chunk,phase=phase,reason=x['reason'],sides=x['sides'],
                updates=x.get('updates',0),pwm_writes=len(writes),
                largest_owner_bytes=max(len(s.split(' ',2)[2].encode()) for s in lines if s.startswith('STATE ')))


BAD = {
    'cached': ('BV,GROUND2,','BV,SPEED5,'),
    'old_duty': ('BV,GROUND2,','BV,SELECT,'),
    'old_pair': ('BV,GROUND2,','BV,PAIR1,'),
    'other_ctl': ('PI_GROUND','PI_ROOM'),
    'other_cps': ('cps=500','cps=320'),
    'other_pwm': ('start=90','start=91'),
    'backward': (',d=F,',',d=R,'),
    'extra_field': ('PI_GROUND','PI_GROUND,lo=0')
}


class Invalid(Ground):
    def message(self,t,x):
        msg = super().message(t,x)
        if msg.startswith('BV,GROUND2,'):
            before, after = BAD[self.case.name]
            assert before in msg
            msg = msg.replace(before,after)
            if self.case.name == 'cached':
                msg = msg.replace('PI_GROUND','PI_ROOM')
            if self.case.name == 'old_duty':
                msg = msg.split(',d=')[0]+',m=DOWN,d=F,lo=90,hi=90,step=1'
            if self.case.name == 'old_pair':
                msg = msg.split(',d=')[0]+',tracks=FF'
        return msg


def check(work):
    rows = [case_result(work,name,'PASS') for name in (
        'equal','steady','phase_13','phase_40','phase_80','tick_boundary','tick_wrap','in_run_wrap')]
    for name,reason,mask in [
        ('fast','ground_speed',3), ('far','ground_distance',3),
        ('far_end','ground_distance',3), ('skew_end','ground_skew',1),
        ('skew','ground_skew',1), ('skew_right','ground_skew',2),
        ('no_right','no_start',2), ('stall','stopped',2), ('reverse','reverse',2),
        ('release','released',0), ('no_keep','ack_timeout',0), ('paused','hold_timeout',0),
        ('repeat_q','owner_closed',0), ('stale_selection','owner_closed',0),
        ('drop_report','bad_tel',0), ('wrong_time','speed_report',0)]:
        rows.append(case_result(work,name,'ABORTED',reason,mask))
    for name in ('wrong_duration','skip','duplicate','drop_last'):
        rows.append(case_result(work,name,'ABORTED','speed_tag'))
    for name in ('old_request','select_goal','strip_select','different_start','plain_start',
                 'level','plain_keep','uart_run'):
        rows.append(case_result(work,name,'ABORTED','stm_rejected'))
    for name in ('estop_run','estop_p','stop_ack_lost','stop_tel_lost'):
        rows.append(case_result(work,name,'UNCONFIRMED'))
    rows.append(case_result(work,'select_lost','ABORTED'))
    assert rows[-1]['pwm_writes'] == 0
    for name in BAD:
        rows.append(case_result(work,name,'IDLE',client_cls=Invalid))
    return rows


def mixed(work, sources, old_esp):
    # Restore precisely the other half of the 114 baseline in this temporary fixture.
    pair = dict(sources)
    for path in sources:
        if (path.name == 'wifi_link_main.c') == old_esp:
            pair[path] = subprocess.check_output(
                ['git','show','4aa589675cd1:./'+str(path.relative_to(FW))],cwd=FW).decode()
    build(work,pair,old_esp)
    if old_esp:
        return case_result(work,'esp114_stm119','ABORTED','stm_rejected',client_cls=Client,mode='PI_ROOM')
    return case_result(work,'esp119_stm114','ABORTED','stm_rejected')


def main():
    if not __debug__:
        raise SystemExit('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guide',action='store_true',help='reconstruct the Markdown in a temporary directory')
    options = parser.parse_args()
    sources = read_sources(options.guide)
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        build(w,sources)
        tests=check(w)
        for old_esp in (True,False):
            subdir = w/str(old_esp)
            subdir.mkdir()
            tests.append(mixed(subdir,sources,old_esp))
    print(json.dumps(tests,indent=2))


if __name__=='__main__':
    main()
