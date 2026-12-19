"""SENSOR-LINK-113. Timing, attribution and PC-only stop regressions."""
import unittest

from room02_profile import END, TRACE, at, example, profile, read, response, timing


class Room02Profile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = profile()
        cls.times = range(300, END, 100)

    def test_archive_at_every_millisecond(self):
        expected = []
        for r in read(TRACE)[142:]:
            expected.extend([(int(r['number']), int(r['goal_L']), int(r['goal_R']))]
                            * int(r['duration']))
        self.assertEqual(len(expected), 2403)
        for t, row in enumerate(expected, 2597):
            q = at(self.plan, t)
            self.assertEqual((q.number, *q.pair), row)

    def test_setup_only_and_end(self):
        self.assertEqual(at(self.plan, 999).pair, (500, 500))
        self.assertEqual(at(self.plan, 1000).pair, (485, 500))
        for ms in (1700, 2596):
            self.assertEqual(at(self.plan, ms).pair, (383, 500))
            self.assertFalse(at(self.plan, ms).number)
        self.assertEqual(at(self.plan, 2597).pair, (381, 500))
        self.assertEqual(at(self.plan, 4999).number, 172)
        for t in (5000, 5050):
            self.assertIsNone(at(self.plan, t))
        with self.assertRaises(ValueError):
            at(self.plan, -1)

    def test_time_over_report_number(self):
        for dt in (100, 101, 120):
            rows, pi = example(self.plan, range(300, END+dt, dt))
            self.assertEqual((pi.closed, pi.pm, pi.integral), ('deadline', (0, 0), (0, 0)))
            for r in rows:
                self.assertLess(r['ms'], END)
                self.assertEqual(r['source'], at(self.plan, r['ms']).number)
                self.assertTrue(all(0 < r['predicted_pm_'+s] <= 100 for s in 'LR'))
        self.assertLess(len(rows), 47)

    def test_phase_coverage(self):
        trials = [timing(self.plan, i) for i in range(100)]
        self.assertEqual(sum(t['selected_169'] for t in trials), 80)
        self.assertEqual(sum(t['selected_172'] for t in trials), 67)
        self.assertEqual(sorted(t['switched_ms'] for t in trials), list(range(2838, 2938)))
        self.assertEqual(sorted(t['selected'] for t in trials), [24]*97+[25]*3)
        self.assertEqual(trials[0]['skipped'], '147 153 158 163 168 172')

    def test_short_goal_can_be_absent(self):
        self.assertEqual([at(self.plan, t).number for t in (4690, 4691, 4770, 4771)],
                         [168, 169, 169, 170])
        rows, pi = example(self.plan, range(380, END, 100))
        self.assertEqual(pi.closed, 'deadline')
        self.assertNotIn(169, [r['source'] for r in rows])
        self.assertNotIn(172, [r['source'] for r in response(self.plan, rows)])

    def test_nominal_example_and_attribution(self):
        rows, _ = example(self.plan, self.times)
        self.assertEqual(len(rows), 47)
        short = next(r for r in rows if r['source'] == 169)
        self.assertEqual((short['ms'], short['synthetic_R'], short['goal_R'],
                          short['predicted_pm_R']), (4700, 256, 230, 53))
        self.assertEqual(len(response(self.plan, rows)), 23)
        rows[-2]['synthetic_R'] += 20
        points = response(self.plan, rows)
        self.assertEqual([(p['source'], p['error_R'], p['error_L_minus_R'])
                          for p in points if p['error_R']], [(169, 20, -20)])

    def test_inconsistent_log(self):
        for field in ('n', 'source', 'goal_L', 'goal_R', 'ms'):
            rows, _ = example(self.plan, self.times)
            rows[28][field] -= 1
            with self.assertRaises(ValueError):
                response(self.plan, rows)

    def test_release_between_ticks(self):
        rows, pi = example(self.plan, self.times, release=4691)
        self.assertEqual((rows[-1]['ms'], pi.closed), (4600, 'released'))
        self.assertEqual(pi.update(4700, (500, 230)), (0, 0))

    def test_bad_feedback_stays_stopped(self):
        for v, reason in ((0, 'lost_motion'), (-1, 'direction')):
            rows, pi = example(self.plan, self.times,
                               lambda t, old: (500, v) if t == 4700 else old)
            self.assertEqual((len(rows), pi.closed), (44, reason))
            pi.receive(4800, 4800, (500, 249))
            self.assertEqual((pi.update(4800, (500, 249)), pi.integral), ((0, 0), (0, 0)))

    def test_missing_or_invalid_input_is_not_completion(self):
        for times, why in (([], 'no_feedback'), ([300, 400], 'feedback_gap'),
                           ([300, 421], 'feedback_gap'), ([300, 300], 'sample'),
                           ([300, 399], 'sample'), ([400, 300], 'clock')):
            _, pi = example(self.plan, times)
            self.assertEqual((pi.closed, pi.pm), (why, (0, 0)))


if __name__ == '__main__':
    unittest.main()
