"""Host-only checks of the saved sources. No board SDK, GPIO, UART or network."""
import argparse
import ast
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'ground_output_125'))
import check125 as previous
from check125 import test
from forward_pair import ForwardPI
from ground119 import profiles

ESP = FW/'esp32_wifi_link/main/wifi_link_main.c'
CORE = FW/'stm32_uart_mvp/Core'


def browser_fixture(src):
    # Compile the selected initializer with the original include directory. The
    # archived offline browser adapter accepts a pair of inline PAGE markers.
    declaration = 'static const char PAGE[] ='
    include = '#include "ui/duty_page.inc"'
    if include in src:
        source = include
    else:
        source = src[src.index(declaration):src.index('#else\n'+declaration)]
    text = subprocess.check_output(['cc', '-E', '-P', '-x', 'c', '-'],
        input=source+'\n', text=True, cwd=ESP.parent)
    html = ast.literal_eval('('+text.split(declaration, 1)[1].strip().removesuffix(';')+')')
    lines = ''.join('    '+json.dumps(line, ensure_ascii=False)+'\n'
                    for line in html.splitlines(keepends=True))
    return test.base.c.offline(declaration+'\n'+lines.rstrip()+';\n#else\n'+declaration)


def instrument(w):
    previous.instrument(w)
    change = test.base.c.change
    for name in ('esp.c', 'stm.c', 'step.inc', 'lanes69.inc'):
        path = w/name
        s = previous.rename_reference(path.read_text())
        if name == 'esp.c':
            s = change(s, 'max[]="BV,GROUND2,', 'max[]="BV,GROUND,')
            s = change(s, 'cps=500,start=90,ctl=PI_GROUND"', 'cps=500,sec=5,limit=2600,start=90,ctl=PI_GROUND"')
            # Resolve the archived fixture calls against the installed parser.
            if (ESP.parent/'bench/bench_ws_parser.inc').is_file():
                s = s.replace('pv_parse(', 'parse_bench_ws_message(')
            for buf in ('state', 'short_buf', 'view'):
                s = change(s, f'char {buf}[512]', f'char {buf}[640]')
        if name == 'stm.c':
            s = change(s, 'ms-first_write==1999U && CASE("last_read")',
                       '((ms-first_write==1999U && CASE("last_read")) || '
                       '(ms-first_write==4999U && CASE("long_read")))')
            s = change(s, 'if (CASE("equal") || CASE("last_equal")) l=r=age/2U;', '''if (CASE("equal") || CASE("last_equal")) l=r=age/2U;
            if (CASE("long_read")) l=r=age/2U;
            if (CASE("match300")) l=r=age*3U/10U;
            if (CASE("match400")) l=r=age*4U/10U;
            if (CASE("late_limit")) l=r=age*4U/10U;''')
        if name == 'lanes69.inc':
            s = s.replace('G,2,500,', 'G2,500,1100,')
            s = change(s, '            ++keep_count;', '''            ++keep_count;
            if (step > 1800 && CASE("swap_goal")) mutate(body,"G2,500,1100,", "G2,400,1100,");
            if (step > 1800 && CASE("swap_keep")) mutate(body,"G2,500,1100,", "G5,500,1100,");
            if (step > 1800 && CASE("swap_limit")) mutate(body,"G2,500,1100,", "G2,500,1099,");''')
            s = change(s, '        if (drive && CASE("mode_drive"))', '''
        if (drive && CASE("swap_report")) mutate(uart,"G2,500,1100,", "G5,500,1100,");
        if (drive && CASE("mode_drive"))''')
            s = change(s, '            assert(!start_sent);', '''            assert(!start_sent);
            if (CASE("old_start")) mutate(body,"G2,500,1100,", "G,2,500,");
            if (CASE("extra_zero")) mutate(body,"G2,500,1100,", "G2,500,01100,");''')
        path.write_text(s)


def build(w):
    files = test.installed()
    native = subprocess.run
    page = browser_fixture(files[ESP])

    def host(args, *rest, **kwargs):
        if CORE/'Src/speed_controller.c' in args:
            instrument(w)
            args = [*args, '-I', CORE/'Src', '-I', ESP.parent]
        return native(args, *rest, **kwargs)

    with patch.object(test.base.c, 'offline', lambda src: page), patch.object(subprocess, 'run', host):
        served = test.base.prev.build(w, files)
    assert served == page and any(f'SENSOR-LINK {v}' in page for v in (133,145,150,159,169,176)) and "connect-src 'none'" in page
    assert 'WebSocket(' not in page
    return page


class Ground(test.Ground):
    def __init__(self, case, mode, goal=500, seconds=2, limit=1100):
        super().__init__(case, mode)
        self.options = f'cps={goal},sec={seconds},limit={limit}'

    def message(self, t, x):
        msg = super().message(t, x)
        return msg.replace('BV,GROUND2,','BV,GROUND,').replace('cps=500,', self.options+',')


def exercise(w, name, goal=500, seconds=2, limit=1100, phase='PASS', reason='', chunk=64):
    c = Ground(test.Case(name, 500, phase=phase, chunk=chunk), test.MODE, goal, seconds, limit)
    lines = c.run(w)
    x = c.states[-1][1]
    writes = test.base.test.outputs(lines)
    assert (x['phase'], x['goal'], x['seconds'], x['limit']) == (phase, goal, seconds, limit), x
    assert not reason or x['reason'] == reason, (name, x)
    if writes:
        assert writes[0][1:] == (90, 90) and writes[-1][1:] == (0, 0)
        assert all(0 < a <= 100 and 0 < b <= 100 for _,a,b in writes[:-1])
    if name in ('last_read','long_read'):
        assert f'EDGE {seconds*1000-1}' in lines and f'STOP_AT {seconds*1000}' in lines
    if phase == 'PASS':
        ticks = [int(s.split('t_ms=')[1]) for s in lines if s.startswith('RX ') and 'DUTY_POINT,' in s]
        assert len(ticks) == 2 and (ticks[1]-ticks[0]) % 2**32 == seconds*1000
        rows = {r[0]:r for _,state in c.states for r in state.get('g',[])[2:]}
        assert x['index'] == 2 and len(rows) == x['updates'] == 10*seconds-3
        pi = ForwardPI()
        for ms, _, l, r, lp, rp in rows.values():
            pi.receive(ms, ms, (goal, goal))
            assert pi.update(ms, (l,r)) == (lp,rp), (ms,l,r,lp,rp)
    assert phase == 'UNCONFIRMED' or (x['fresh'] and not any(x[k] for k in ('left','right','lc','rc')))
    print(name, goal, seconds, limit, phase, x['reason'], x['updates'])


class Invalid(Ground):
    def message(self, t, x):
        msg = super().message(t, x)
        if msg.startswith('BV,GROUND,'):
            old, new = BAD[self.case.name]
            assert old in msg
            msg = msg.replace(old, new)
        return msg


BAD = {
    'cached': ('BV,GROUND,', 'BV,GROUND2,'),
    'no_time': (',sec=2,limit=1100', ''),
    'too_long': ('sec=2', 'sec=6'),
    'time_pad': ('sec=2', 'sec=02'),
    'bad_time': ('sec=2', 'sec=3'),
    'bad_speed': ('cps=500', 'cps=401'),
    'goal_overflow': ('cps=500', 'cps=4294967296'),
    'too_far': ('limit=1100', 'limit=1101'),
    'limit_zero': ('limit=1100', 'limit=0'),
    'limit_pad': ('limit=1100', 'limit=01100'),
    'limit_long': ('cps=500,sec=2,limit=1100', 'cps=300,sec=5,limit=1601'),
    'repeat_field': ('sec=2', 'sec=2,sec=5'),
    'unknown_mode': ('PI_GROUND', 'PI_ROOM'),
    'backward': (',d=F,', ',d=R,'),
    'other_pwm': ('start=90', 'start=91'),
}


def regression(w):
    # Use the previous fault set against the new SELECT schema.
    runner = test.case_result

    def adapted(*args, **kwargs):
        kwargs['client_cls'] = Invalid if kwargs.get('client_cls') == test.Invalid else Ground
        return runner(*args, **kwargs)

    with patch.object(test, 'case_result', adapted), patch.object(test, 'BAD', BAD):
        results = test.check(w)
    print('2 s regression', len(results), 'including invalid requests', len(BAD),
          'peak snapshot bytes', max(r['largest_owner_bytes'] for r in results))


def main():
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        page = build(w)
        for seconds, (fixed, scale) in profiles()[1].items():
            for goal in profiles()[0]:
                exercise(w, {300:'match300', 400:'match400', 500:'equal'}[goal],
                         goal, seconds, fixed+scale*goal)
        regression(w)
        exercise(w, 'last_read')
        exercise(w, 'long_read', 500, 5, 2600)
        for name in ('swap_goal', 'swap_keep', 'swap_limit', 'old_start', 'extra_zero', 'swap_report'):
            exercise(w, name, phase='ABORTED',
                     reason='speed_tag' if name == 'swap_report' else 'stm_rejected')
        for goal, duration, limit in [(300,2,350), (400,5,1250), (500,5,1900)]:
            exercise(w, 'late_limit', goal, duration, limit, 'ABORTED', 'ground_distance')
        for name, reason in [('fast','ground_speed'), ('skew','ground_skew'),
                             ('release','released'), ('no_keep','ack_timeout'),
                             ('stall','stopped'), ('paused','hold_timeout')]:
            exercise(w, name, 400, 5, 2100, 'ABORTED', reason)
        exercise(w, 'estop_run', 300, 5, 1600, 'UNCONFIRMED')
        if args.browser:
            from browser133 import check
            check(w, page)


if __name__ == '__main__':
    main()
