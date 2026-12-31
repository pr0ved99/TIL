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
    import compare_goal60 as compare
except ModuleNotFoundError as exc:
    if exc.name not in ("rclpy", "nav2_msgs"):
        raise
    audit = None


class GoalSelection(unittest.TestCase):
    def test_reference(self):
        np.testing.assert_allclose(goal60.goal(), [.791302851, .053004862, 1.228554215],
                                   rtol=0., atol=1e-8)

    def test_only_xy_tolerance_changes(self):
        archive = goal60.HARNESS.with_name("2026-12-14_sensor_link_27")/"inputs/precise.yaml"
        with tempfile.TemporaryDirectory() as tmp:
            params = goal60.write_params30(Path(tmp))
            saved = params.read_bytes()
            self.assertEqual(saved.count(b"xy_goal_tolerance: 0.03"), 1)
            self.assertEqual(saved.replace(b"xy_goal_tolerance: 0.03", b"xy_goal_tolerance: 0.05"),
                             archive.read_bytes())
            with self.assertRaises(FileExistsError):
                goal60.write_params30(Path(tmp))
        self.assertIn("simulate", goal60.runner30().co_names)

    def test_reject_unreviewed_script_or_tolerance(self):
        with self.assertRaisesRegex(ValueError, "Review archived input"):
            goal60.variant(goal60.HARNESS/"run.py", "not the reviewed digest", {})
        with self.assertRaisesRegex(ValueError, "30 or 50"):
            goal60.launch(Path("no_output"), 40)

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

    def test_parameter_readback_matters(self):
        original = json.loads((goal60.BASELINE/"run.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            params = goal60.write_params30(directory)
            requested = dict(original, xy_override_m=.03)
            with self.assertRaisesRegex(ValueError, "changed simulator"):
                audit.contract(directory, requested, original, 30)
            params.write_bytes(params.read_bytes().replace(b"yaw_goal_tolerance: 0.12",
                                                           b"yaw_goal_tolerance: 0.22"))
            with self.assertRaisesRegex(ValueError, "controller file changed"):
                audit.contract(directory, dict(requested, tolerances=[.03, .12]), original, 30)

    def test_scoring_radius_remains_independent(self):
        target = [0., 0., 0.]
        position = [.0327, 0., .01]
        row = {"status": 4, "duration_s": 6.1,
               "approach": dict(last_mm_s=31., below80_ms=960., max_after_zero_mm=.12),
               "world": audit.pose_error(position, target, [.03, .12]),
               "common_50mm": audit.pose_error(position, target, [.05, .12])["within"]}
        result = compare.stats([row])
        self.assertEqual(result["within_50mm"], 1)
        self.assertEqual(result["within_setting"], 0)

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

    def test_both_tolerances_replay(self):
        root = goal60.LOG/"2026-12-31_drive_goal30"
        groups = compare.comparison(root)
        self.assertEqual(groups, json.loads((root/"summary.json").read_text()))
        self.assertEqual(compare.render(root, groups), (root/"compare.html").read_text())
        self.assertEqual(groups["50"]["stats"]["within_50mm"], 2)
        self.assertEqual(groups["30"]["stats"]["within_50mm"], 3)
        self.assertEqual(groups["30"]["stats"]["within_setting"], 2)
        for group in groups.values():
            self.assertEqual(group["stats"]["nav2_success"], 3)
            for row in group["trials"]:
                self.assertEqual(row["clocks"]["post_gazebo_nonzero"], 0)
