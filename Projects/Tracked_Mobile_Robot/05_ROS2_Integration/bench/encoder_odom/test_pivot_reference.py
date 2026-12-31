"""Offline geometry, camera compensation, and archived pivot observations."""
import math
import unittest

import numpy as np
import pivot_reference as pivot


class ReferenceTests(unittest.TestCase):
    def test_frame_and_scale(self):
        self.assertAlmostEqual(pivot.track_scale(), 233/542)

    def test_rotation_and_bounds(self):
        self.assertAlmostEqual(pivot.rot(-90).imag, 1)
        self.assertAlmostEqual(pivot.rot(90).imag, -1)
        low, high = pivot.radii(8, 2, -90)
        self.assertAlmostEqual(low, 6/math.sqrt(2))
        self.assertAlmostEqual(high, 10/math.sqrt(2))
        with self.assertRaises(ValueError):
            pivot.radii(8, 2, 0)

    def test_transfer_uses_both_windows_and_scale(self):
        frames = [dict(window="pre", right_px=2, down_px=4, scale=1, yaw_deg=0),
                  dict(window="post", right_px=3, down_px=2, scale=1.5, yaw_deg=-90)]
        self.assertAlmostEqual(pivot.fitted(frames, 2), -1+1j)
        self.assertAlmostEqual(pivot.fitted(frames, 0), 1-2j)

    def test_upright_retains_translation(self):
        # Raw point at (4, 6) relative to the origin includes camera offset (1, 2).
        a = np.zeros((41, 41), dtype=np.uint8)
        a[26, 24] = 255
        for camera_yaw in (0, -15):
            row = dict(bg_right_px=1, bg_down_px=2, bg_deg=camera_yaw, yaw_deg=-90-camera_yaw,
                       right_px=103, down_px=-50)
            self.assertEqual(pivot.upright(a, (20, 20), row)[17, 24], 255)

    def test_outline_restores_axes_before_subtracting(self):
        quiet = [dict(frame=1, window="pre", yaw_deg=0), dict(frame=2, window="post", yaw_deg=-90)]
        rows = [dict(frame=t, left=0, right=4, left_top=1, left_bottom=5,
                     right_top=1, right_bottom=5) for t in range(3)]
        original, shift = pivot.outline(quiet, rows, (1, 2))
        self.assertEqual(original, 1+1j)
        self.assertAlmostEqual(shift, -2)

    def test_detect_symmetric_tracks_and_reject_blank(self):
        a = np.zeros((800, 800), dtype=np.uint8)
        with self.assertRaises(ValueError):
            pivot.edges(a, (400, 400), *pivot.NOMINAL)
        for x in (129, 671):
            a[95:706, x-43:x+44] = 75
        self.assertEqual(pivot.midpoint(pivot.edges(a, (400, 400), *pivot.NOMINAL)), 400+400j)

    def test_saved_cases(self):
        rows = pivot.read(pivot.SAVED)
        self.assertEqual(len(rows), 2*9*9)
        short, long = list(pivot.summarize(rows))
        self.assertLess(short["max_radius_mm"], long["min_radius_mm"])
        self.assertAlmostEqual(long["min_radius_mm"], 19.402, places=3)
        self.assertLess(long["max_offset_mm"], .25)
        self.assertAlmostEqual(long["transferred_mm"], 13.053, places=3)
        self.assertGreater(long["gap_5px_mm"], 11.5)
        self.assertGreater(min(long[k] for k in ("edge_min_mm", "left_tips_mm", "right_tips_mm")), 10)
        self.assertLess(long["ekf_max_mm"], .18)
        for corrupt in [rows[1:], rows+[rows[0]]]:
            with self.assertRaises(ValueError):
                list(pivot.summarize(corrupt))


if __name__ == "__main__":
    unittest.main()
