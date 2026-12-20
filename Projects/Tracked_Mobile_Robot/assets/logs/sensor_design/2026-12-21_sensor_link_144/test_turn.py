import math
import unittest

from turn import compare, encoder_deg


class TestYaw(unittest.TestCase):
    def test_logged_counts(self):
        self.assertAlmostEqual(encoder_deg(-1544, 1080), 55.823, places=3)
        self.assertAlmostEqual(encoder_deg(-1055, 796), 39.378, places=3)
        self.assertEqual(encoder_deg(1800, 1800), 0)

    def test_equal_and_opposite(self):
        for sign in (1, -1):
            self.assertAlmostEqual(encoder_deg(-sign*2000, sign*2000), sign*85.0956, places=4)

    def test_translated_left_turn(self):
        r = compare(-2000, 2000, (0, 50, 0, -50), (-47, 4, 53, 4))
        self.assertAlmostEqual(r['video_deg'], 90)
        self.assertAlmostEqual(r['midpoint_shift_mm'], 5)
        self.assertEqual(r['mark_span_mm'], [100, 100])

    def test_right_turn_across_angle_wrap(self):
        self.assertAlmostEqual(compare(500, -500, (-1, -1, 1, 1),
                                       (-1, 1, 1, -1))['video_deg'], -90)

    def test_reject_bad_inputs(self):
        for a, b, stop in [(0, 1, (1, 0, 0, 0)), (4, 5, (1, 0, 0, 0)),
                           (-1, 1, (1, 1, 1, 1)), (-1, 1, (math.nan, 0, 0, 1)),
                           (-1, 1, (0, -1, 0, 1))]:
            with self.assertRaises(ValueError):
                compare(a, b, (0, 1, 0, -1), stop)
