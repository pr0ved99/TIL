"""Offline checks. Replay saved messages only, even when ROS 2 is installed."""
import json
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

import goal60

try:
    import analyze_goal60 as audit
except ModuleNotFoundError as exc:
    if exc.name not in ("rclpy", "nav2_msgs"):
        raise
    audit = None


class GoalSelection(unittest.TestCase):
    def test_reference(self):
        np.testing.assert_allclose(goal60.goal(), [.791302851, .053004862, 1.228554215],
                                   rtol=0., atol=1e-8)

    def test_reject_existing_directory_before_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                goal60.launch(Path(directory))


@unittest.skipIf(audit is None, "Source ROS 2 Jazzy to deserialize Nav2 records")
class GoalArrival(unittest.TestCase):
    def test_errors_before_rounding(self):
        target = [0., 0., 0.]
        def inside(p):
            return audit.pose_error(p, target, [.05, .12])["within"]

        self.assertTrue(inside([.05, 0., .12]))
        self.assertTrue(inside([.03, .04, math.tau]))
        self.assertFalse(inside([.050000001, 0., 0.]))
        self.assertFalse(inside([0., 0., -.120001]))

    def test_tf_listener_count(self):
        def nodes(values):
            return audit.node_names({"nodes": values})

        self.assertEqual(nodes(["transform_listener_impl_abc"]), nodes(["transform_listener_impl_001"]))
        self.assertNotEqual(nodes(["transform_listener_impl_abc"]*2), nodes(["transform_listener_impl_001"]))
        self.assertNotEqual(nodes(["other_abc"]), nodes(["other_001"]))

    def test_station_orientation_required(self):
        run = audit.original.read(goal60.BASELINE/"run.json")
        with self.assertRaisesRegex(ValueError, "wrong destination"):
            audit.request_check(goal60.BASELINE, run, [*run["goal_xy_deg"][:2], .5])

    def test_terminal_zero_and_continuous_rest(self):
        commands = np.array([[0., .1], [.1, .065], [.2, 0.], [.3, 0.]])
        odom = np.array([[0., 0, 0, 0, .1], [.2, 0, 0, 0, 0.],
                         [.21, 0, 0, 0, -.002], [.24, 0, 0, 0, .001]])
        world = np.array([[0., 0., 0.], [.2, .02, 0.], [.3, .0203, .0004]])
        row = audit.final_approach(commands, odom, world)
        self.assertEqual(row["zero_to_still_ms"], 40.)
        self.assertEqual(row["max_after_zero_mm"], .5)
        self.assertEqual(row["below80_ms"], 100.)
        with self.assertRaisesRegex(ValueError, "missing terminal zero"):
            audit.final_approach(commands[:2], odom, world)
        with self.assertRaisesRegex(ValueError, "continuous rest"):
            audit.final_approach(commands, odom[:-1], world)

    def test_saved_arrivals(self):
        root = goal60.LOG/"2026-12-31_drive_goal60"
        rows = audit.compare(root)
        self.assertEqual(rows, json.loads((root/"summary.json").read_text()))
        self.assertEqual([r["world"]["within"] for r in rows.values()], [True, True, False, True])
        self.assertEqual(audit.render(root, rows), (root/"compare.html").read_text())
        for r in rows.values():
            self.assertTrue(r["estimate"]["within"])
            self.assertEqual(r["clocks"]["post_gazebo_nonzero"], 0)
            self.assertTrue(r["stop"]["stop_samples"] > 50)
