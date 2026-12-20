"""Offline regression checks. All marker positions in these tests are synthetic."""
import json
import unittest

from measure import HERE, archive, fixed_view, measure


class DistanceTest(unittest.TestCase):
    def setUp(self):
        self.log = json.loads(next(HERE.parent.glob('2026-12-20_sensor_link_140/*-1-1.json')).read_text())

    def test_archives_match_original_counts_and_report_times(self):
        keys = {135: ('zero_pwm_ms', 'zero_cps_ms'),
                137: ('first_pwm_zero_report_ms', 'first_cps_zero_report_ms'),
                140: ('first_pwm_zero_report_after_deadline_ms', 'first_cps_zero_report_after_deadline_ms')}
        runs = list(archive())
        self.assertEqual(len(runs), 15)
        self.assertEqual(sum(r['result'] == 'PASS' for r in runs), 14)
        self.assertEqual([(r['batch'], r['session'], r['reason']) for r in runs if r['result'] != 'PASS'],
                         [(135, 3, 'released')])
        for r in runs:
            batch = r['batch']
            path = HERE.parent / f'2026-12-20_sensor_link_{batch}' / 'summary.json'
            rows = json.loads(path.read_text())['runs']
            old, = [x for x in rows if x['file'] == r['source']]
            self.assertEqual(old['result'], r['result'])
            self.assertEqual(old['delta_counts'], [r['left_ct'], r['right_ct']])
            self.assertAlmostEqual(r['track_mean_mm'], sum(old['delta_counts'])/2*9.64*14/1560, places=3)
            for k, field in zip(keys[batch], ('first_off_report_rel_end_ms', 'first_idle_report_rel_end_ms')):
                self.assertEqual(r[field], old[k] - (0 if batch == 140 else 5000))
            for k in ('forward_mm','lateral_mm','stop_distance_mm'):
                self.assertIsNone(r[k])

    def test_left_drift_without_turn(self):
        r = fixed_view(self.log, 100, [200, 150, 200, 350], [194, 20, 194, 220])
        self.assertEqual((r['forward_mm'], r['lateral_mm'], r['heading_change_deg']), (65, 3, 0))
        self.assertEqual(r['forward_minus_track_mm'], -86.7)
        self.assertIsNone(r['stop_distance_mm'])

    def test_right_turn_about_midpoint(self):
        r = fixed_view(self.log, 100, [200,100,100,100], [190,130,110,70])
        self.assertAlmostEqual(r['heading_change_deg'], -36.86989765)
        self.assertEqual((r['forward_mm'], r['lateral_mm'], r['span_change_pct']), (0,0,0))

    def test_scale_change_visible(self):
        r = fixed_view(self.log, 100, [100,0,0,0], [110,0,0,0])
        self.assertAlmostEqual(r['span_change_pct'], 10)

    def test_measured_displacements(self):
        r = measure(self.log, (148, 1, 150, -3))
        self.assertEqual((r['forward_mm'], r['lateral_mm'], r['front_minus_rear_lateral_mm']), (149,-1,4))
        self.assertIsNone(r['stop_distance_mm'])

    def test_invalid_markers(self):
        for span, start, end in ((0,[1,0,0,0],[1,0,0,0]), (100,[0]*4,[1,0,0,0]),
                                 (100,[1,0,0,0],[0]*4), (100,[1,0,0,0],[float('nan')]*4)):
            with self.assertRaises(ValueError):
                fixed_view(self.log, span, start, end)

    def test_foreign_drive(self):
        t = next(t for _, t in self.log['telemetry'] if t['left_pwm'])
        t['encoder_arm_seq'] += 1
        with self.assertRaises(ValueError):
            measure(self.log)

    def test_no_start(self):
        self.log['telemetry'] = [(ms,t) for ms,t in self.log['telemetry'] if t['stm_t_ms'] >= 18400]
        with self.assertRaises(ValueError):
            measure(self.log)

    def test_repeated_end_report_does_not_confirm_rest(self):
        rows = self.log['telemetry']
        stop = next(i for i, (_,t) in enumerate(rows) if t['stm_t_ms'] > 23335)
        self.log['telemetry'] = rows[:stop] + rows[-1:]*3
        with self.assertRaises(ValueError):
            measure(self.log)

    def test_no_air(self):
        self.log['surface'] = 'air'
        with self.assertRaises(ValueError):
            measure(self.log)


if __name__ == '__main__':
    unittest.main()
