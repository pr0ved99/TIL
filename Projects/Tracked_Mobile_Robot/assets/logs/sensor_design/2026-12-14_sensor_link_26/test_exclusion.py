"""Offline regression checks for the user-reported drop near the shoe cabinet."""
import unittest
import numpy as np
from scene import (ORIGINAL, GRID, CASES, RADIUS, CELL, ORIGIN, LIMIT_Y,
                   START, HERE, goal)
from verify import read, evaluate


class ShoeCabinet(unittest.TestCase):
    def test_mask_orientation_and_original(self):
        self.assertEqual(ORIGINAL[13,51],254)
        self.assertTrue((GRID[:20]==0).all())
        np.testing.assert_array_equal(GRID[20:],ORIGINAL[20:])
        self.assertAlmostEqual(LIMIT_Y-ORIGIN[1],1.0)
        self.assertEqual(np.count_nonzero(ORIGINAL!=GRID),1465)

    def test_goal_shift_in_map_frame(self):
        old=goal(CASES['old'])
        new=goal(CASES['bend'])
        np.testing.assert_allclose(np.subtract(new,old),[-.10,.60,0],rtol=0,atol=1e-9)
        self.assertEqual(new[2],-90)
        self.assertAlmostEqual(new[1]-RADIUS-LIMIT_Y,.045)

    def test_nearest_acceptable_grid_column_at_requested_height(self):
        for x,d in [(51,.175),(50,.225),(49,.275)]:
            xy=ORIGIN+CELL*np.array([x+.5,25.5])
            outcome=evaluate(np.array([xy,xy]))
            self.assertAlmostEqual(outcome['occupied']['center_m'],d)
            self.assertEqual(outcome['clear_of_planning_disk'],x==49)

    def test_full_route_including_connection(self):
        for run in ('run01','run02'):
            path=read(HERE/run/'bend.json')['poses']
            route=evaluate(np.array([START]+path)[:,:2])
            self.assertTrue(route['clear_of_planning_disk'])
            self.assertAlmostEqual(route['strip_planner_margin_mm'],45)
            self.assertAlmostEqual(route['occupied']['planner_margin_mm'],20)
            self.assertEqual(read(HERE/run/'old.json')['poses'],[])
            self.assertEqual(read(HERE/run/'requested.json')['poses'],[])
