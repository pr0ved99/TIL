"""Check the new decision criteria, not the actual firmware or the physical stop."""
import unittest
from dataclasses import replace
from compare import GROUND, MAP, Sample, floor_summary, replay, stop_reason, trace

ORIGIN = Sample(0, 0, 0, 0, 0)
BELOW = Sample(1999, 1099, 1000, 999, 500)


class ProposedLimits(unittest.TestCase):
    def test_just_below(self):
        self.assertIsNone(stop_reason(BELOW, ORIGIN))

    def test_equality_is_terminal(self):
        cases = [('time_limit', dict(ms=2000)), ('count_limit', dict(left=1100, right=1001)),
                 ('count_limit', dict(left=1001, right=1100)), ('skew_limit', dict(right=999)),
                 ('skew_limit', dict(left=900)), ('speed_limit', dict(cps_l=1000)),
                 ('speed_limit', dict(cps_r=1000))]
        for reason, changes in cases:
            with self.subTest(**changes):
                self.assertEqual(stop_reason(replace(BELOW, **changes), ORIGIN), reason)

    def test_early_and_late_observations(self):
        self.assertEqual(stop_reason(replace(BELOW, ms=2004), ORIGIN), 'time_limit')
        self.assertEqual(stop_reason(replace(BELOW, left=1103, right=1090), ORIGIN), 'count_limit')
        self.assertEqual(stop_reason(replace(BELOW, ms=1950, left=800), ORIGIN), 'skew_limit')

    def test_fault_precedes_normal_finish(self):
        for reason in ('estop', 'stale', 'release', 'stall', 'link_lost'):
            self.assertEqual(stop_reason(replace(BELOW, ms=2000), ORIGIN, fault=reason), reason)
        self.assertEqual(stop_reason(replace(BELOW, ms=2000, right=999), ORIGIN), 'skew_limit')

    def test_no_replay_beyond_first_stop(self):
        def stream():
            yield replace(BELOW, ms=1900, left=880)
            self.fail('stop was ignored')
        self.assertEqual(replay(stream())['reason'], 'skew_limit')

    def test_bad_sample_or_direction(self):
        self.assertEqual(stop_reason(BELOW, BELOW), 'invalid_time')
        self.assertEqual(stop_reason(replace(BELOW, ms=2000, left=1098), BELOW), 'reverse')
        self.assertEqual(stop_reason(replace(BELOW, cps_r=-1), ORIGIN), 'reverse')
        self.assertEqual(replay([BELOW])['reason'], 'end_of_data')

    def test_archived_air_samples(self):
        for start, counts in ((0, (992, 921)), (100, (1034, 960))):
            result = replay(trace(start))
            self.assertEqual(result, dict(reason='time_limit', ms=2000,
                                          left=counts[0], right=counts[1]))

    def test_archived_floor_regime(self):
        g = floor_summary(GROUND)
        self.assertEqual((g['segments'], g['forward_samples']), (1, 13))
        self.assertEqual(g['first_off_counts'], [1064, 1062])
        self.assertEqual(g['stable_counts'], [1076, 1074])
        self.assertEqual(floor_summary(MAP)['forward_samples'], 1496)


if __name__ == '__main__':
    unittest.main(verbosity=2)
