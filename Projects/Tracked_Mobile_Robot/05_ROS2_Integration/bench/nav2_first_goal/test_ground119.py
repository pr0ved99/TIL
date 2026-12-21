"""Synthetic operator-tab data, independent of the C harness. No network or files."""
from copy import deepcopy
import unittest

from ground119 import metrics, recover


def capture(seconds=2):
    log = dict(version=119, surface='carpet', boot=77, session=2, sel=1, overflow=False,
               states=[], telemetry=[[1, dict(source='STM_UART',boot_id=77)]],
               result=dict(verified=True, phase='PASS'))
    rows = []
    for n in range(seconds*10-2):
        if n:
            rows.append([200+100*n,202+100*n,500,490,92,100])
        frame = dict(kind='pv_state', boot=77, session=2, owner=2, sel=1, target=0, phase='RUNNING',
                     index=1, level=90, sides=0, reason='', fresh=True, proposed=0,
                     left=92, right=100, lc=500, rc=490, updates=n, ctl='PI_GROUND',
                     goal=500, capL=0, capR=n, g=[4,100,*rows[-2:]] if n else [0,0])
        log['states'].append([300+n*100,frame])
    log['states'].append([1000*seconds+500,dict(frame,phase='PASS',index=2,level=0,proposed=90,
                                    left=0,right=0,lc=0,rc=0)])
    return log


class TestGround119(unittest.TestCase):
    def test_repeated_and_recovered(self):
        for skip in range(1,18):
            log = capture()
            del log['states'][skip]
            log['states'].insert(1,deepcopy(log['states'][1]))
            meta, rows = recover(log)
            self.assertEqual((meta['terminal'],len(rows)),('PASS',17))
            self.assertEqual(metrics(rows)['cap_pct'],[0,100])

    def test_selected_speed(self):
        for goal in (400, 500):
            log = dict(capture(), ui=130, goal=goal)
            for _, state in log['states']:
                state['goal'] = goal
            meta, rows = recover(log)
            self.assertEqual((meta['ui'], meta['goal']), (130, goal))
            self.assertEqual(metrics(rows, meta['goal'])['mae_cps'],
                             [100, 90] if goal == 400 else [0, 10])
            log['states'][5][1]['goal'] = 900-goal
            with self.assertRaisesRegex(ValueError, 'other run'):
                recover(log)

    def test_goal_identity(self):
        for fields in [dict(ui=130), dict(ui=130, goal=450), dict(ui=125, goal=400),
                       dict(ui=130, goal='400'), dict(ui=130, goal=500.0), dict(ui=131)]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                recover(dict(capture(), **fields))
        self.assertNotIn('goal', recover(dict(capture(), ui=125))[0])

    @staticmethod
    def profile(goal=400, seconds=5, limit=2100):
        config = dict(goal=goal, seconds=seconds, limit=limit)
        log = dict(capture(seconds), ui=133, **config)
        for _, state in log['states']:
            state.update(config)
        return log

    def pivot(self):
        log = self.profile()
        log.update(ui=176, motion='D', liftedTurn=False, startPm=137,
                   launch=[137, -137], powerAttempt='first')
        for _, x in log['states']:
            x.update(motion='D', launch=[137, -137], level=137 if x['index'] == 1 else 0,
                     proposed=137 if x['phase'] == 'PASS' else 0)
            x['right'] = -x['right']
            x['rc'] = -x['rc']
            x['g'] = x['g'][:2] + [[ms, at, l, -r, lp, -rp] for ms, at, l, r, lp, rp in x['g'][2:]]
        log['states'][0][1].update(left=137, right=-137, lc=120, rc=-30, launchSampleMs=100)
        return log

    def test_pivot_early_stop(self):
        log = self.pivot()
        stopped = dict(log['states'][0][1], phase='ABORTED', left=0, right=0, lc=0, rc=0,
                       reason='ground_skew', sides=1)
        del stopped['launchSampleMs']
        log['states'] = [log['states'][0], deepcopy(log['states'][0]), [600, stopped]]
        log['result']['phase'] = 'ABORTED'
        meta, rows = recover(log)
        self.assertFalse(rows or meta['piReported'])
        self.assertEqual(meta['launchSamples'], [dict(ms=100, cps=[120, -30])])
        self.assertIsNone(meta['firstPIAppliedMs'])
        self.assertEqual(meta['reason'], 'ground_skew')

    def test_pivot_pi_handoff(self):
        log = self.pivot()
        # A queued TEL can predate the first correction.
        log['states'][1][1].update(left=137, right=-137, launchSampleMs=250)
        for attempt in ('first', 'repeat', 'unknown'):
            meta, rows = recover(dict(log, powerAttempt=attempt))
            self.assertEqual((meta['powerAttempt'], meta['firstPIAppliedMs'], len(rows)), (attempt, 302, 47))
            self.assertEqual(meta['firstPICps'], [500, -490])
        for i, patch in ((0, dict(left=136)), (1, dict(launchSampleMs=300)),
                         (1, dict(launchSampleMs=100)), (2, dict(right=-137)),
                         (2, dict(launchSampleMs=250))):
            altered = deepcopy(log)
            altered['states'][i][1].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                recover(altered)
        for patch in (dict(ui=169), dict(powerAttempt='yes'), dict(powerAttempt=None),
                      dict(launch=[137,137]), dict(startPm=0), dict(startPm=201)):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                recover(dict(log, **patch))
        with self.assertRaises(ValueError):
            recover(dict(log, startPm=201, launch=[201, -201], states=[]))
        with self.assertRaises(ValueError):
            recover(dict(log, ui=169, states=[], powerAttempt='first'))

    def test_pivot_late_handoff(self):
        log = self.pivot()
        for _, state in log['states']:
            for row in state['g'][2:]:
                row[0] += 200
                row[1] += 200
        log['states'] = log['states'][:2]
        with self.assertRaisesRegex(ValueError, 'late PI handoff'):
            recover(log)

    def test_launch_setting(self):
        log = self.profile()
        log.update(ui=169, motion='W', liftedTurn=False, startPm=90, launch=[90, 90])
        for _, state in log['states']:
            state.update(motion='W', launch=[90, 90])
        log['states'][0][1].update(left=90, right=90)
        self.assertEqual(recover(log)[0]['startPm'], 90)
        for value in (0, 101, True, 90.0, None, 91):
            with self.subTest(value=value), self.assertRaises(ValueError):
                recover(dict(log, startPm=value))
        for i, changes in ((0, dict(level=89)), (0, dict(left=89)),
                           (2, dict(launch=[90, 91])), (-1, dict(proposed=89))):
            altered = deepcopy(log)
            altered['states'][i][1].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                recover(altered)
        with self.assertRaises(ValueError):
            recover(dict(log, ui=159))
        del log['startPm']
        with self.assertRaises(ValueError):
            recover(log)
        self.assertNotIn('startPm', recover(dict(log, ui=159))[0])

    def test_profiles(self):
        for seconds in (2, 5):
            for goal in (300, 400, 500):
                ceiling = 1100 if seconds == 2 else 100+5*goal
                for limit in (ceiling, ceiling-1):
                    meta, rows = recover(self.profile(goal, seconds, limit))
                    self.assertEqual((meta['seconds'],meta['goal'],meta['limit']), (seconds,goal,limit))
                    self.assertEqual(len(rows), seconds*10-3)
                    self.assertEqual(metrics(rows, goal)['window_ms'], seconds*1000-400)

    def test_profile_mismatch(self):
        for key, value in [('seconds', 2), ('limit', 2000), ('goal', 300),
                           ('limit', 2100.0), ('seconds', None)]:
            log = self.profile()
            log['states'][9][1][key] = value
            with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                recover(log)
        for changes in [dict(limit=0),dict(limit=2101),dict(seconds=3),dict(goal=350),
                        dict(seconds='5'),dict(ui=130),dict(limit=True),dict(limit=1.5)]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                recover(dict(self.profile(), **changes))

    def test_short_capture_cannot_pass_as_long(self):
        log = self.profile(400, 2, 1100)
        log['seconds'] = 5
        for _, state in log['states']:
            state['seconds'] = 5
        with self.assertRaisesRegex(ValueError, 'completion mismatch'):
            recover(log)

    def test_two_missing(self):
        log = capture()
        del log['states'][5:7]
        with self.assertRaisesRegex(ValueError,'missing row'):
            recover(log)

    def test_no_terminal(self):
        log = capture()
        log['states'].pop()
        meta, rows = recover(log)
        self.assertEqual(len(rows),17)
        self.assertEqual(meta['terminal'],'UNCONFIRMED')
        self.assertFalse(meta['final_zero_confirmed'])

    def test_abort_before_first_correction(self):
        log = capture()
        log['states'] = log['states'][:1]
        log['states'][0][1].update(phase='ABORTED',reason='no_start',sides=3,
                                   left=0,right=0,lc=0,rc=0)
        log['result']['phase'] = 'ABORTED'
        meta, rows = recover(log)
        self.assertEqual(meta['terminal'],'ABORTED')
        self.assertEqual(metrics(rows)['cap_pct'],[None,None])

    def test_corruption(self):
        for field, value in (('phase','WAIT'),('owner',5),('sel',3),('boot',1),
                             ('updates',18),('ctl','PI'),('goal',300),('capL',2)):
            log = capture()
            log['states'][5][1][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                recover(log)
        for field, value in ((0,2000),(1,795),(2,0),(3,1000),(4,101),(5,-1)):
            log = capture()
            log['states'][5][1]['g'][-1][field] = value
            with self.subTest(index=field), self.assertRaises(ValueError):
                recover(log)
        log = capture()
        log['states'][-1][1]['left'] = 90
        with self.assertRaisesRegex(ValueError,'missing final zero'):
            recover(log)
        log = capture()
        log['telemetry'][0][1]['boot_id'] = 99
        with self.assertRaisesRegex(ValueError,'other telemetry'):
            recover(log)

    def test_weighting_excludes_first_partial_window(self):
        stats = metrics([[300,301,100,300,100,92], [400,402,450,450,91,93],
                         [520,520,550,500,92,100]])
        self.assertEqual(stats['window_ms'],220)
        self.assertEqual(stats['mean_cps'],[504.545,477.273])
        self.assertEqual(stats['mean_abs_gap_cps'],27.273)
        self.assertEqual(stats['mae_cps'],[50.0,22.727])
        self.assertEqual(stats['cap_pct'],[33.333,33.333])


if __name__ == '__main__':
    unittest.main()
