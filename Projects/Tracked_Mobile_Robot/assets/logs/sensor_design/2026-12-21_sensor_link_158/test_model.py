"""Offline arithmetic checks. No hardware or firmware build."""
import unittest

from model import Proposal, SCALE, trim, update

PROPOSED = Proposal(True, 'bounded')
ZERO = (0, 0)


class PivotTest(unittest.TestCase):
    def test_leader_swap_and_stop(self):
        for gap, amount in ((0, 0), (10, 0), (11, 1), (30, 20), (50, 40), (99, 40)):
            self.assertEqual(trim(gap), (0, amount))
            self.assertEqual(trim(-gap), (amount, 0))
        for gap in (-101, -100, 100, 101):
            for mode in (Proposal(), PROPOSED):
                with self.assertRaisesRegex(ValueError, 'ground_skew'):
                    update('A', ZERO, (1000, 1000 + gap), (-400, 400), 100, mode)

    def test_which_track_is_ahead(self):
        for turn, cps, ahead_left, ahead_right in (
            ('A', (-400, 400), (-79, 79), (-83, 75)),
            ('D', (400, -400), (75, -79), (79, -75)),
        ):
            for travel, expected in [((150, 100), ahead_left), ((100, 150), ahead_right)]:
                self.assertEqual(update(turn, ZERO, travel, cps, 120, PROPOSED), (expected, ZERO))

    def test_no_residual_trim_at_equal_progress(self):
        state = ZERO
        for i in range(1, 21):
            distance = 40 * i
            out, state = update('A', state, (distance, distance + 60), (-400, 400), 100, PROPOSED)
            self.assertEqual((out, state), ((-83, 75), ZERO))
        out, state = update('A', state, (900, 900), (-400, 400), 100, PROPOSED)
        self.assertEqual((out, state), ((-83, 79), ZERO))

    def test_saturation_and_integrator_limits(self):
        first, state = update('A', ZERO, (38, 128), (-120, 410), 100, PROPOSED)
        self.assertEqual(first, (-100, 74))
        self.assertEqual(state, (0, -200000))
        out, state = update('A', (12*SCALE, -10*SCALE), (600, 600), (-390, 410), 100, PROPOSED)
        self.assertEqual((out, state), ((-96, 68), (12*SCALE, -10*SCALE)))
        out, state = update('A', state, (650, 630), (-410, 390), 100, PROPOSED)
        self.assertEqual(state, (11800000, -9800000))

    def test_reject_invalid_windows_and_direction(self):
        for travel, cps, dt in [
            ((0, 10), (-120, 400), 99), ((50, 50), (-400, 400), 121),
            ((2100, 2099), (-400, 400), 100), ((1, -1), (-400, 400), 100),
            ((50, 50), (0, 400), 100), ((50, 50), (-400, 0), 100),
            ((50, 50), (400, 400), 100), ((50, 50), (-400, -400), 100),
            ((50, 50), (-1000, 400), 100), ((50, 50), (-400, 1000), 100)
        ]:
            with self.subTest(travel=travel, cps=cps, dt=dt), self.assertRaises(ValueError):
                update('A', ZERO, travel, cps, dt, PROPOSED)


if __name__ == '__main__':
    unittest.main()
