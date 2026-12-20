"""Test the guide (default), renamed baseline or saved edits on the host. No device I/O."""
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
FIXTURE = FW.parent/'assets/logs/sensor_design/2026-12-20_sensor_link_123/output'
sys.path.insert(0, str(FIXTURE))
import diagnose
import check119 as test
import browser119


# The reference revision and archived host fixtures predate the naming cleanup.
# Adapt those in memory, never change the board sources under test.
NAMES = dict(row.split() for row in (HERE/'identifier_changes.tsv').read_text().splitlines())


def rename_reference(text):
    return re.sub(r'\b[A-Za-z_]\w*\b',lambda m: NAMES.get(m[0],m[0]),text)


def sources(saved, baseline=False):
    documents = {}
    expected = {}
    for row in (HERE/'sources.txt').read_text().splitlines():
        before, after, name = row.split()
        expected[name] = before if baseline else after
        if saved or baseline:
            data = (FW/name).read_bytes()
        else:
            old = subprocess.check_output(['git','show','63a4bbcd:./'+name],cwd=FW)
            data = rename_reference(old.decode()).encode()
            assert hashlib.sha256(data).hexdigest() == before, name
        documents[name] = data.decode().splitlines(True)
    if not (saved or baseline):
        last = {k:len(v)+1 for k,v in documents.items()}
        for part in (HERE/'README.md').read_text().split('\n### ')[1:]:
            m = re.match(r'\[(\d+)(?:~(\d+))?행\]\(../../([^#]+)#L(\d+)\) 교체',part)
            assert m and m[1] == m[4], part[:60]
            name, lo, hi = m[3], int(m[1]), int(m[2] or m[1])
            assert 0 < lo <= hi < last[name], name
            last[name] = lo
            code, = re.findall(r'\x60{3}c\n(.*?)\x60{3}',part,re.S)
            documents[name][lo-1:hi] = code.splitlines(True)
    files = test.read_sources(True)
    for name,lines in documents.items():
        data = ''.join(lines)
        assert hashlib.sha256(data.encode()).hexdigest() == expected[name], name
        files[FW/name] = data
    for path in files:
        if str(path.relative_to(FW)) not in documents:
            assert path.read_text() == files[path], path
    return files


def instrument(w):
    # Reuse the 123 timing/refused-write injection without modifying its source.
    hook = diagnose.HOOK.replace('++ms;', 'ms += CASE("too_late") ? 2U : 1U;')
    hook = hook.replace('CASE("last_ms")', 'CASE("too_late") || CASE("last_ms")')
    hook = hook.replace('    return HAL_GetTick();', r"""
    if (pwm_attempts && !edges && !strcmp(caller,"apply_motor_output") &&
        ms-first_write==1999U && CASE("last_read")) {
        static unsigned reads;
        if (++reads==2U) {
            printf("EDGE %u\n",ms-first_write);
            ++edges;
            ++ms;
        }
    }
    return HAL_GetTick();""")
    hook = hook.replace('CASE("write_change")',
                        '(CASE("write_change") || CASE("bad_site") || CASE("legacy") || '
                        'CASE("bad_field") || CASE("bad_arm") || CASE("bad_size"))')
    # The host scheduler and the simulated STM32 clock advance independently.
    # Read the latter at the stop call, including the injected tick.
    hook = hook.replace('#include "uart_mvp_protocol.c"', r"""
static void track_motor_stop(void) {
    if (pwm_attempts && edges) printf("STOP_AT %u\n",ms-first_write);
    motor_output_stop_all();
}
#define motor_output_stop_all() track_motor_stop()
#include "uart_mvp_protocol.c"
#undef motor_output_stop_all
""")
    with patch.object(diagnose, 'HOOK', hook):
        diagnose.instrument(w)
    lane = w/'lanes69.inc'
    s = test.base.c.change(lane.read_text(), '        if (drive && CASE("mode_drive"))', r'''
        char *site_field = strstr(uart,",site=5,");
        if (site_field) {
            if (CASE("legacy")) strcpy(site_field,"\n");
            if (CASE("bad_site")) site_field[6]='0';
            if (CASE("bad_arm")) strstr(uart,"arm=")[4]='0';
            if (CASE("bad_field")) strcpy(site_field,",site=5,ql=1,ql=1,qr=1,al=1,ar=1\n");
            if (CASE("bad_size")) strcpy(site_field,",site=5,ql=32768,qr=1,al=1,ar=1\n");
        }
        if (drive && CASE("mode_drive"))''')
    lane.write_text(s)


def build(w, edits, baseline=False):
    files = test.installed()
    files.update(edits)
    native = subprocess.run

    def host(args, *rest, **kwargs):
        controller = FW/'stm32_uart_mvp/Core/Src/speed_controller.c'
        if controller in args:
            for path,source in edits.items():
                if path.name in ('duty_trial.h','uart_frame_parser.c','speed_controller.c','speed_controller.h'):
                    (w/path.name).write_text(source)
            (test.instrument if baseline else instrument)(w)
            # These temporary host files still refer to the old symbols.
            for fname in ('esp.c','stm.c','step.inc','lanes69.inc'):
                fixture = w/fname
                fixture.write_text(rename_reference(fixture.read_text()))
            args = [w/controller.name if p == controller else p for p in args]
        return native(args,*rest,**kwargs)

    with patch.object(subprocess,'run',host):
        page = test.base.prev.build(w,files)
    version = 'SENSOR-LINK 119' if baseline else 'SENSOR-LINK 125'
    assert version in page and "connect-src 'none'" in page and 'WebSocket(' not in page
    for path,source in edits.items():
        if path.name != 'wifi_link_main.c':
            assert (w/path.name).read_text() == source
    return page


def exercise(w,name):
    passing = name in ('last_ms','last_equal','last_read','mid_ms','early_ms')
    phase = 'PASS' if passing else 'ABORTED'
    client = test.Ground(test.Case(name,500,phase=phase,chunk=64),test.MODE)
    lines = client.run(w)
    state = client.states[-1][1]
    writes = test.base.test.outputs(lines)
    events = [s for s in lines if s.startswith(('EDGE ','REFUSED '))]
    assert len(events)==1, (name,events)
    if name in ('last_ms','last_equal','last_read','too_late'):
        assert events==['EDGE 1999']
    assert state['phase']==phase and state['fresh']
    assert all(state[k]==0 for k in ('left','right','lc','rc'))
    assert not writes or writes[-1][1:]==(0,0)
    assert all(0<a<=100 and 0<b<=100 for _,a,b in writes[:-1])
    observer, = [json.loads(s[9:]) for s in lines if s.startswith('OBSERVER ')]
    assert 'out' not in observer
    stops = [int(s.split()[1]) for s in lines if s.startswith('STOP_AT ')]
    if passing:
        assert stops and stops[0] == 2000, (name,stops)
        assert state['index']==2 and state['updates']==17 and 'out' not in state
        ticks = [int(s.split('t_ms=')[1]) for s in lines if s.startswith('RX ') and 'DUTY_POINT,' in s]
        assert len(ticks)==2 and (ticks[1]-ticks[0])%2**32==2000, ticks
        assert writes[-1][0]-writes[0][0]<=2000, (name,writes,ticks)
    elif name.startswith('bad_'):
        assert state['reason']=='invalid_abort' and 'out' not in state, (name,state)
    else:
        assert state['reason']=='output', (name,state)
        if name=='legacy':
            assert 'out' not in state
        elif name=='too_late':
            assert stops and stops[0]==2001
            assert state['out'][:2]==[3,2001] and state['updates']==17
        elif name=='write_start':
            assert state['out']==[5,0,90,90,0,0] and not writes
        else:
            assert state['out']==[5,370,100,100,90,90], state
    return dict(test=name,phase=phase,reason=state['reason'],details=state.get('out'),
                injection=events[0],stop_ms=stops[0] if stops else None,
                reports=state['updates'],final_zero=True)


def browser_output(w,page):
    # Route the existing browser driver's equal-speed case to our clock and
    # write-error scenarios. Only change the test process argument, not JS.
    original = subprocess.Popen
    with TemporaryDirectory() as tmp, browser119.web.Chrome(Path(tmp)) as browser:
        browser.resize(980,900)
        for scenario,hint in (
                ('last_equal','이제 키를 놓아도 돼'),
                ('too_late','출력 적용 시각 초과 · 2001 ms'),
                ('write_change','PWM 설정 실패 · 370 ms · 요청 100/100‰ · 직전 적용 90/90‰'),
                ('legacy','출력 오류 · 세부 기록 없음')):
            def route(args,*rest,**kwargs):
                if args[:2]==[str(w/'pair'),'equal']:
                    args = [args[0],scenario,*args[2:]]
                return original(args,*rest,**kwargs)

            action = 'normal' if scenario=='last_equal' else scenario
            with patch.object(subprocess,'Popen',route):
                data = browser119.trial(w,browser,page,'carpet',action)
            meta,rows = browser119.recover(data)
            assert data['ui']==125 and meta['version']==119 and meta['final_zero_confirmed']
            assert hint in meta['window_message'], (scenario,meta)
            details = [s['out'] for _,s in data['states'] if 'out' in s]
            if scenario=='write_change':
                assert details and all(d==[5,370,100,100,90,90] for d in details)
            elif scenario=='too_late':
                assert details and all(d[:2]==[3,2001] for d in details)
            else:
                assert not details
            if scenario=='last_equal':
                assert len(rows)==17 and meta['terminal']=='PASS'
            else:
                assert meta['terminal']=='ABORTED'
            print(scenario,meta['terminal'],meta['window_message'])


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--saved',action='store_true',help='read hand-entered sources')
    mode.add_argument('--baseline',action='store_true',help='read renamed sources before guide edits')
    parser.add_argument('--browser',action='store_true',help='also run offline Chrome tests')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        page = build(w,sources(args.saved,args.baseline),args.baseline)
        cases = test.check(w)
        extra = [] if args.baseline else [exercise(w,name) for name in (
            'early_ms','mid_ms','last_ms','last_equal','last_read','too_late','write_start','write_change',
            'legacy','bad_site','bad_arm','bad_field','bad_size')]
        print(json.dumps(dict(regression=cases,diagnostics=extra),indent=2))
        if args.browser:
            browser119.check(w,page)
            if not args.baseline:
                browser_output(w,page)


if __name__=='__main__':
    main()
