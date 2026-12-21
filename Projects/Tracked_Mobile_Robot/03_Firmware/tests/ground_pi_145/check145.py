"""Host-only signed PI tests. No SDK, device or Wi-Fi connection."""
from pathlib import Path
import argparse
import json
import os
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'ground_pi_133'))
import check133 as base
from check133 import test


# Direction of the synthetic encoders is chosen by the test, independently
# of both the decoded UART profile and the controller's actual PWM writes.
def instrument(w):
    path = w / 'stm.c'
    change = test.base.c.change
    src = path.read_text()
    # The intentionally throttled reader can queue more bytes than the
    # archived fixture's 1 KiB backlog. Only the test queue is enlarged.
    src = change(src, 'char pending[1024];', 'char pending[8192];')
    src = change(src, '        if (run) {', '''        if (CASE("backlog") && step > selected_ms) chunk = 64;
        if (run) {''')
    # The delayed startup PING can arrive after the simulated selection time.
    src = change(src, 'if (!strcmp(expected,"IDLE")) assert(!app_tx',
                 'if (CASE("backlog")) assert(app_tx==1 && !stop_sent && !seen_result && !start_sent);'
                 ' else if (!strcmp(expected,"IDLE")) assert(!app_tx')
    src = change(src, 'unsigned count=0;\n    uint32_t start3=', '''unsigned count=0;
    const char *turn=getenv("TMR_TEST_TURN");
    assert(turn && (*turn=='A' || *turn=='D'));
    const int ls=*turn=='A' ? -1 : 1, rs=-ls;
    uint32_t start3=''')
    src = change(src, 'htim3.counter=(start3-(uint32_t)dir*l)&65535U;', '''if (CASE("long_read") || CASE("lift_result")) l=r=age*4U/10U;
            if (CASE("uneven")) { l=age*39U/100U; r=age*40U/100U; }
            if (CASE("launch_skew")) { l=age/5U; r=age*7U/10U; }
            if (CASE("wrong_left")) l=age*3U/10U;
            if (CASE("wrong_right_track")) r=age*3U/10U;
            if (CASE("slow_pair")) l=r=age/8U;
            htim3.counter=(start3-(uint32_t)(CASE("wrong_left") ? -ls : ls)*l)&65535U;''')
    src = change(src, 'htim5.counter=start5+(uint32_t)dir*r;',
                 'htim5.counter=start5+(uint32_t)(CASE("wrong_right_track") ? -rs : rs)*r;')
    src = change(src, 'left*dir>0 && right*dir>0', 'left*ls>0 && right*rs>0')
    src = change(src, 'if (pwm_attempts && edges)', 'if (pwm_attempts && (edges || CASE("lift_applied")))')
    src = change(src, '    return motor_output_set_signed(left,right);', '''    if (CASE("lift_applied") && pwm_attempts==1U) left=-90;
    return motor_output_set_signed(left,right);''')
    path.write_text(src)
    path = w / 'esp.c'
    path.write_text(change(path.read_text(), '    pv_message_t msg={0};\n    CHECK(parse_bench_ws_message(max,', """
    pv_message_t msg={0};
    const uint8_t lift[]="BV,GROUND,b=4294967295,s=4294967295,q=4294967295,k=4294967295,d=A,cps=400,sec=5,limit=2100,start=95/90,ctl=PI_AIR_LEFT";
    CHECK(parse_bench_ws_message(lift,sizeof lift-1,&msg) && msg.plan.ground.turn==GROUND_LIFTED_LEFT);
    CHECK(parse_bench_ws_message(max,"""))
    path = w / 'lanes69.inc'
    src = change(path.read_text(), '            assert(!start_sent);', '''            assert(!start_sent);
            if (CASE("lift_start")) mutate(body,"GLL5,", "GAA5,");
            if (CASE("lift_bad")) mutate(body,"GLL5,", "GLA5,");
            if (CASE("old_to_lift")) mutate(body,"GAA5,", "GLL5,");
            if (CASE("turn_start")) mutate(body,"GAA5,", "GDD5,");
            if (CASE("turn_bad")) mutate(body,"GAA5,", "GAD5,");
            if (CASE("turn_plain")) mutate(body,"GAA5,", "G5,");''')
    src = change(src, '            ++keep_count;', '''            ++keep_count;
            if (step > 2000 && CASE("lift_keep")) mutate(body,"GLL5,", "GAA5,");
            if (step > 2000 && CASE("turn_keep")) mutate(body,"GAA5,", "GDD5,");''')
    src = change(src, '        if (drive && CASE("swap_report"))', '''        if (drive && CASE("turn_report")) mutate(uart,"GAA5,", "GDD5,");
        if (drive && CASE("lift_report")) mutate(uart,"GLL5,", "GAA5,");
        if (result && CASE("lift_result")) mutate(uart,"GLL5,", "GAA5,");
        if (CASE("lift_telemetry") && strstr(uart,"left_pwm=-95,")) mutate(uart,"left_pwm=-95,", "left_pwm=-90,");
        if (drive && CASE("turn_sign")) mutate(uart,",lc=-", ",lc=");
        if (drive && CASE("turn_pwm")) mutate(uart,",lp=-", ",lp=");
        if (drive && CASE("swap_report"))''')
    path.write_text(src)


DENY = {
    'wrong_label': ('PI_LEFT', 'PI_RIGHT'),
    'no_pivot': ('PI_LEFT', 'PI_GROUND'),
    'wrong_key': (',d=A,', ',d=F,'),
    'wrong_cps': ('cps=400', 'cps=500'),
    'wrong_duration_pivot': ('sec=5,limit=2100', 'sec=2,limit=1100'),
    'wrong_limit': ('limit=2100', 'limit=2101'),
}


DENY_LIFT = {
    'wrong_start_L': ('95/90', '94/90'),
    'wrong_start_R': ('95/90', '95/95'),
    'reversed_pair': ('95/90', '90/95'),
    'missing_pair': ('95/90', '90'),
    'noncanonical': ('95/90', '095/90'),
    'legacy_label': ('PI_AIR_LEFT', 'PI_LEFT'),
    'other_key': (',d=A,', ',d=D,'),
    'other_goal': ('cps=400', 'cps=500'),
    'other_limit': ('limit=2100', 'limit=2101'),
    'other_time': ('sec=5', 'sec=4'),
}


def configured_turn_pm():
    # Older revisions shared a single start setting with straight travel.
    definitions = {}
    for line in (base.FW/'shared/ground_pi.h').read_text().splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0] == '#define' and fields[1] in ('GROUND_TURN_START_PM', 'GROUND_START_PM'):
            definitions[fields[1]] = int(fields[2])
    pm = definitions.get('GROUND_TURN_START_PM', definitions.get('GROUND_START_PM'))
    assert pm is not None and 0 < pm <= 100, definitions
    return pm


class Pivot(base.Ground):
    manual = 'PI_RIGHT_START' in (base.ESP.parent/'bench/bench_ws_parser.inc').read_text()
    turn_pm = configured_turn_pm()

    def message(self, t, x):
        if self.case.name == 'backlog':
            self.states.append((t, x))
            return ''
        msg = super().message(t, x)
        if not msg.startswith('BV,GROUND,'):
            return msg
        if self.turn == 'L':
            msg = msg.replace(',d=F,', ',d=A,').replace('start=90,ctl=PI_GROUND', 'start=95/90,ctl=PI_AIR_LEFT')
            deny = DENY_LIFT
        else:
            msg = msg.replace(',d=F,', f',d={self.turn},')
            msg = msg.replace('PI_GROUND', 'PI_LEFT' if self.turn == 'A' else 'PI_RIGHT')
            if self.manual and self.case.name != 'stale_start':
                msg += '_START'
            msg = msg.replace('start=90,', f'start={self.turn_pm},')
            deny = DENY
        if self.case.name in deny:
            a, b = deny[self.case.name]
            assert a in msg
            msg = msg.replace(a, b)
        return msg


def run(w, turn, name, phase='PASS', reason=None, limit=2100, chunk=64, turn_pm=Pivot.turn_pm):
    c = Pivot(test.Case(name, 500, phase=phase, chunk=chunk), test.MODE, 400, 5, limit)
    c.turn = turn
    c.turn_pm = turn_pm
    motion = 'A' if turn == 'L' else turn
    with patch.dict(os.environ, TMR_TEST_TURN=motion):
        lines = c.run(w)
    writes = test.base.test.outputs(lines)
    x = c.states[-1][1]
    if name == 'backlog':
        assert not writes and all(s['phase'] == 'WAIT' and not s['ticket']
                                  for t, s in c.states if t <= 860)
        assert any(s.startswith('TX ') and 'PING,' in s for s in lines)
        print(turn, 'backlog WAIT at selection, no ticket or PWM')
        return
    if phase == 'IDLE':
        assert not writes and not next(json.loads(s[4:]) for s in lines if s.startswith('ACK '))['accepted']
        print(turn, name, 'REJECTED before PWM')
        return
    ls, rs = (-1, 1) if motion == 'A' else (1, -1)
    launch = (-95, 90) if turn == 'L' else (turn_pm*ls, turn_pm*rs)
    assert x['launch'] == list(launch), x
    assert (x['phase'], x['motion'], x['goal'], x['seconds'], x['limit']) == (phase, motion, 400, 5, limit), x
    assert not reason or x['reason'] == reason, (name, x)
    if name == 'lift_applied':
        # The readback check must stop output before POINT or a PI update.
        first_stop = next(int(s.split()[1]) for s in lines if s.startswith('STOP_AT '))
        assert first_stop <= 5 and not writes and x['updates'] == x['index'] == 0
    elif name in ('stale_uart', 'pm_header', 'pm_legacy', 'pm_zeros', 'turn_start', 'turn_bad', 'turn_plain', 'paused', 'lift_start', 'lift_bad', 'old_to_lift', 'level'):
        assert not writes
    else:
        assert writes[0][1:] == launch and writes[-1][1:] == (0, 0), writes
        # Only the selected launch can exceed the ordinary PI envelope.
        assert all(0 < ls*a <= 100 and 0 < rs*b <= 100 for _,a,b in writes[1:-1]), writes
        if turn != 'L' and turn_pm > 100:
            assert writes[1][0] - writes[0][0] <= 500, writes
        assert writes[-1][0]-writes[0][0] <= 5000
    if phase != 'UNCONFIRMED':
        assert x['fresh'] and not any(x[k] for k in ('left','right','lc','rc'))
    if phase == 'PASS':
        rows = {r[0]:r for _,s in c.states for r in s.get('g',[])[2:]}
        assert x['index'] == 2 and len(rows) == x['updates'] == 47
        ticks = [int(s.split('t_ms=')[1]) for s in lines if s.startswith('RX ') and 'DUTY_POINT,' in s]
        assert len(ticks) == 2 and (ticks[1]-ticks[0]) % 2**32 == 5000
        if name == 'long_read':
            assert 'EDGE 4999' in lines and 'STOP_AT 5000' in lines
        assert all(0 < ls*l < 1000 and 0 < rs*r < 1000 and 0 < ls*lp <= 100 and 0 < rs*rp <= 100
                   for _,_,l,r,lp,rp in rows.values())
        if name == 'slow_pair':
            assert x['capL'] and x['capR']
        if name == 'match400':
            assert all(r[2:] == [ls*400, rs*400, ls*79, rs*79] for r in rows.values())
        if name == 'uneven':
            assert any(ls*r[4] > rs*r[5] for r in rows.values())
    if name == 'launch_skew':
        assert x['updates'] == 0 and x['sides'] == 2 and len(writes) == 2, (x, writes)
        assert writes[1][0] - writes[0][0] <= 210, writes
    if name == 'write_change':
        assert x['out'][4:] == list(launch), x
    print(turn, name, phase, x['reason'], x['updates'], 'chunk', chunk)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true')
    args = parser.parse_args()
    assert __debug__
    original = base.instrument
    def inject(w):
        original(w)
        instrument(w)
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        with patch.object(base, 'instrument', inject):
            page = base.build(w)
        assert any(f'SENSOR-LINK {v}' in page for v in (145,150,159,169,176))
        for turn in 'ADL':
            for name in ('match400', 'uneven', 'slow_pair', 'long_read'):
                run(w, turn, name)
            run(w, turn, 'match400', chunk=8)
            run(w, turn, 'backlog', 'IDLE', chunk=1)
            for name, why in [('wrong_left','reverse'), ('wrong_right_track','reverse'),
                              ('fast','ground_speed'), ('skew','ground_skew'), ('no_right','no_start'),
                              ('release','released'), ('no_keep','ack_timeout'), ('write_change','output'),
                              ('stall','stopped'), ('paused','hold_timeout')]:
                run(w, turn, name, 'ABORTED', why)
            run(w, turn, 'late_limit', 'ABORTED', 'ground_distance', limit=850)
            run(w, turn, 'estop_run', 'UNCONFIRMED')
        for name in DENY:
            run(w, 'A', name, 'IDLE')
        for name in ('turn_start', 'turn_bad', 'turn_plain', 'turn_keep'):
            run(w, 'A', name, 'ABORTED', 'stm_rejected')
        for name in ('turn_report','turn_sign','turn_pwm'):
            run(w, 'A', name, 'ABORTED', 'speed_tag' if name == 'turn_report' else 'speed_report')
        for name in DENY_LIFT:
            run(w, 'L', name, 'IDLE')
        for name in ('lift_start', 'lift_bad', 'lift_keep', 'level'):
            run(w, 'L', name, 'ABORTED', 'stm_rejected')
        run(w, 'A', 'old_to_lift', 'ABORTED', 'stm_rejected')
        for name in ('lift_report', 'lift_result'):
            run(w, 'L', name, 'ABORTED', 'speed_tag')
        run(w, 'L', 'lift_telemetry', 'ABORTED', 'bad_tel')
        run(w, 'L', 'skew_right', 'ABORTED', 'ground_skew')
        run(w, 'L', 'launch_skew', 'ABORTED', 'ground_skew')
        run(w, 'L', 'lift_applied', 'ABORTED', 'arm_sample')
        if args.browser:
            from browser133 import web, trial
            with TemporaryDirectory() as temp, web.Chrome(Path(temp)) as browser:
                browser.resize(980,900)
                for turn in 'ADL':
                    actions = ['normal', 'shorter', 'keyup', 'motion']
                    if turn == 'L':
                        actions.append('launch')
                    for action in actions:
                        with patch.dict(os.environ, TMR_TEST_TURN='A' if turn == 'L' else turn):
                            trial(w, browser, page, 400, 5, 2100, action, turn, turn_pm=Pivot.turn_pm)
    print('PASS signed pivot PI (host only)')


if __name__ == '__main__':
    main()
