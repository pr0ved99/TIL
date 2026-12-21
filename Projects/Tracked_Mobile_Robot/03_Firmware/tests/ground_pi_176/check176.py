"""Host-only exercise of manual pivot launch and the transition to PI."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ground_pi_145'))
import check145 as pivot


def main(browser):
    base = pivot.base
    original = base.instrument

    def inject(w):
        original(w)
        pivot.instrument(w)
        change = pivot.test.base.c.change
        stm = w / 'stm.c'
        stm.write_text(change(stm.read_text(), 'level>=-100 && level<=100',
                              'abs(left)<=200 && abs(right)<=200'))
        stm.write_text(change(stm.read_text(), 'abs(right)<=100 && (left || !right)',
                              '(left || !right) && (abs(right)<=100 || right==-left)'))
        stm.write_text(change(stm.read_text(), 'if (CASE("slow_pair"))',
            'if (CASE("late_pair")) l=r=(age>300U ? (age-300U)*4U/10U : 0U);\n'
            '            if (CASE("slow_pair"))'))
        esp = w / 'esp.c'
        esp.write_text(change(esp.read_text(), '    const uint8_t lift[]=', """    const uint8_t pivot_max[]="BV,GROUND,b=4294967295,s=4294967295,q=4294967295,k=4294967295,d=D,cps=400,sec=5,limit=2100,start=200,ctl=PI_RIGHT_START";
    CHECK(parse_bench_ws_message(pivot_max,sizeof pivot_max-1,&msg) && msg.plan.ground.start_pm==200);
    const uint8_t lift[]="""))
        path = w / 'lanes69.inc'
        s = change(path.read_text(), '            assert(!start_sent);', '''            assert(!start_sent);
            if (CASE("stale_uart")) mutate(body,"lo=137,hi=137,","lo=138,hi=138,");
            if (CASE("pm_header")) mutate(body,"P137,","P138,");
            if (CASE("pm_legacy")) mutate(body,"P137,","");
            if (CASE("pm_zeros")) mutate(body,"P137,","P037,");''')
        s = change(s, '            ++keep_count;', '''            ++keep_count;
            if (step > 2000 && CASE("pm_keep")) mutate(body,"P137,","P138,");''')
        s = change(s, '        if (drive && CASE("swap_report"))', '''        if (drive && CASE("pm_report")) mutate(uart,"P137,","P138,");
        if (drive && CASE("swap_report"))''')
        path.write_text(s)

    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        with patch.object(base, 'instrument', inject):
            page = base.build(w)
        assert 'SENSOR-LINK 176' in page
        for turn in 'AD':
            for pm in (1, 9, 10, 90, 99, 100, 101, 120, 137, 199, 200):
                pivot.run(w, turn, 'match400', turn_pm=pm)
            for pm in (0, '09', '1.1', -1, 201, 65537, 4294967295):
                pivot.run(w, turn, 'invalid_pm', 'IDLE', turn_pm=pm)
            pivot.run(w, turn, 'stale_start', 'IDLE', turn_pm=100)
            for case in ('stale_uart', 'pm_header', 'pm_legacy', 'pm_zeros', 'pm_keep'):
                pivot.run(w, turn, case, 'ABORTED', 'stm_rejected', turn_pm=137)
            pivot.run(w, turn, 'pm_report', 'ABORTED', 'speed_tag', turn_pm=137)
            for case, why in [('fast','ground_speed'), ('launch_skew','ground_skew'),
                              ('no_right','no_start'), ('no_keep','ack_timeout'),
                              ('late_pair','launch_timeout'), ('wrong_left','reverse'), ('release','released'),
                              ('write_change','output'), ('stall','stopped')]:
                pivot.run(w, turn, case, 'ABORTED', why, turn_pm=200)
            pivot.run(w, turn, 'estop_run', 'UNCONFIRMED', turn_pm=200)
        if browser:
            from browser133 import web, trial
            with TemporaryDirectory() as profile, web.Chrome(Path(profile)) as chrome:
                chrome.resize(980, 900)
                for turn in 'AD':
                    with patch.dict(os.environ, TMR_TEST_TURN=turn):
                        for pm in (1, 137, 200):
                            trial(w, chrome, page, 400, 5, 2100, motion=turn, turn_pm=pm)
                        for action in ('no_right', 'late_pair'):
                            trial(w, chrome, page, 400, 5, 2100, action, turn, turn_pm=137)
    print('PASS manual A/D launch and independent PI ceiling (host only)')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true')
    assert __debug__
    main(parser.parse_args().browser)
