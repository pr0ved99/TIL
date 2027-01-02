import unittest
from types import SimpleNamespace
import numpy as np

from reference import compare, distance, ray_cells


class StaticChecks(unittest.TestCase):
    def setUp(self):
        self.room = SimpleNamespace(grid=np.array([[254, 0, 0, 205]]), origin=np.zeros(2), step=.05)
        self.pose = np.array([.025, .025, 0.])

    def test_first_cell_vs_whole_run(self):
        self.assertEqual(ray_cells(self.room, self.pose, np.zeros(2), [1, 0]),
                         dict(cell=[1, 0], along_ray_mm=[25., 75.], contiguous_end_mm=125.))

    def test_unknown_blocks_comparison(self):
        self.room.grid[0, 1] = 205
        with self.assertRaises(ValueError):
            ray_cells(self.room, self.pose, np.zeros(2), [1, 0])

    def test_equal_scan_weights(self):
        dense = np.repeat([[1., 0.]], 10, axis=0)
        sparse = np.array([[2., 0.], [1., .05], [-1., 0.]])
        self.assertEqual(distance([dense, sparse, sparse], np.zeros(2), [1, 0])["p10_p50_p90_mm"][1], 2000.)

    def test_same_plane_required(self):
        self.assertNotIn("relative_to_rear_normal_deg", compare({}, left_tip_mm=300))
        self.assertEqual(compare({}, left_tip_mm=300, right_tip_mm=300)["relative_to_rear_normal_deg"], 0.)
        self.assertAlmostEqual(compare({}, left_tip_mm=300, right_tip_mm=310)["relative_to_rear_normal_deg"], 2.46)
        with self.assertRaises(ValueError):
            compare({}, left_tip_mm=float("nan"))


if __name__ == "__main__":
    unittest.main()
