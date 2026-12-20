"""Synthetic signed tracks. No measured angle or firmware runtime is implied."""
from copy import deepcopy
import unittest
from measure_turn import measure
from test_ground119 import capture
from ground119 import recover


def fixture(key):
    ls, rs = (-1, 1) if key == 'A' else (1, -1)
    config = dict(motion=key, goal=400, seconds=5, limit=2100)
    log = dict(capture(5), ui=145, **config)
    for _, state in log['states']:
        state.update(config)
        if state['phase'] == 'RUNNING':
            state.update(left=ls*92, right=rs*100, lc=ls*400, rc=rs*390)
        for row in state['g'][2:]:
            row[2:] = [ls*400,rs*390,ls*92,rs*100]
    tel = log['telemetry'] = []
    for t in range(0, 5301, 100):
        on = 100 <= t < 5100
        elapsed = max(0, min(t-100, 5000))
        tel.append([t,dict(source='STM_UART', boot_id=77, stm_t_ms=t, encoder_t_ms=t,
                   left_count=str(4000+ls*elapsed*400//1000), right_count=str(-500+rs*elapsed*390//1000),
                   encoder_valid=True, encoder_arm_valid=True, encoder_arm_seq=4,
                   startup_state='READY', stm_connected=True, stm_stale=False, drop=0, err=0,
                   state='ARMED' if on else 'DISARMED', left_pwm=ls*92*on, right_pwm=rs*100*on,
                   left_cps=ls*400*on, right_cps=rs*390*on, gyro=None)])
    return log


class TestPivot(unittest.TestCase):
    def test_video(self):
        for key, sign in [('A', 1), ('D', -1)]:
            a = measure(fixture(key), (0,50,0,-50), (-50*sign,0,50*sign,0))
            self.assertEqual(a['video_deg'], 90*sign)
            self.assertEqual(a['midpoint_shift_mm'], 0)
            self.assertAlmostEqual(a['encoder_deg'], 84.03*sign, delta=.02)
            self.assertEqual((a['goal_L'],a['goal_R']), (-400*sign,400*sign))
            self.assertEqual(a['speed']['mae_cps'], [0,10])
            self.assertEqual(a['speed']['mean_abs_gap_cps'], 10)
            self.assertEqual(a['speed']['cap_reports'], [0,47])

    def test_encoder_only(self):
        a = measure(fixture('A'))
        self.assertIsNone(a['video_deg'])
        self.assertIsNone(a['midpoint_shift_mm'])
        self.assertEqual(a['gyro_reports'], 0)

    def test_bad_profile_or_sign(self):
        src = fixture('D')
        for changes in (dict(ui=133),dict(motion='F'),dict(motion='A'),dict(goal=500),
                        dict(seconds=3),dict(limit=2101)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                recover(dict(src, **changes))
        for field in ('motion', 'left', 'right', 'capR'):
            item = deepcopy(src)
            state = item['states'][12][1]
            state[field] = 'W' if field == 'motion' else -state[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                recover(item)
        for i in range(2,6):
            item = deepcopy(src)
            item['states'][1][1]['g'][2][i] *= -1
            with self.subTest(i=i), self.assertRaises(ValueError):
                recover(item)

    def test_no_angle_without_endpoints(self):
        for field, value in [('left_pwm',92), ('encoder_arm_seq', 7), ('stm_stale', True)]:
            log = fixture('A')
            log['telemetry'][10][1][field] = value
            with self.assertRaises(ValueError):
                measure(log)
        log = fixture('D')
        log['telemetry'][-1][1]['right_count'] = '42'
        with self.assertRaises(ValueError):
            measure(log)
        log = fixture('D')
        log['result']['verified'] = False
        with self.assertRaises(ValueError):
            measure(log)
        with self.assertRaises(ValueError):
            measure(fixture('D'), (0,50,0,-50))


if __name__ == '__main__':
    unittest.main()
