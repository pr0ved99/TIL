"""Offline tests for the Gazebo-only limited-speed 60 cm arrivals."""
import json
from pathlib import Path
import unittest

import numpy as np

import goal60

try:
    import analyze_goal60 as audit
    import compare_dv1_loop as loop
except ModuleNotFoundError as exc:
    if exc.name not in ("rclpy", "nav2_msgs"):
        raise
    audit = None


class DV1Simulation(unittest.TestCase):
    def test_straight_turn_and_stop(self):
        zero = (0.,)*6
        self.assertEqual(goal60.dv1_twist(zero), zero)
        for sign in (-1, 1):
            top = sign*0.043256410256410256
            self.assertEqual(goal60.dv1_twist((sign*.1, *zero[1:])), (top, *zero[1:]))
            turn = goal60.dv1_twist((*zero[:5], sign*.39))
            self.assertEqual(turn[:5], zero[:5])
            self.assertAlmostEqual(turn[5], 2*top/.233)

    def test_curvature_survives_scaling_to_integer_targets(self):
        v, *_, w = goal60.dv1_twist((.10, 0., 0., 0., 0., .20))
        self.assertAlmostEqual(v+.1165*w, .043256410256410256)
        self.assertAlmostEqual((v-.1165*w)/(v+.1165*w), .0767/.1233, delta=.00101)

    def test_invalid_inputs_do_not_become_commands(self):
        for v, vy, w in ((.11, 0, 0), (.05, .001, 0), (0, 0, .4), (float("nan"), 0, 0)):
            with self.assertRaises(ValueError):
                goal60.dv1_twist((v, vy, 0., 0., 0., w))

    def test_only_the_progress_radius_is_different(self):
        old = goal60.params30()
        self.assertEqual(old, goal60.params30(500))
        self.assertIn(b"movement_time_allowance: 10.0", old)
        self.assertEqual(old.replace(b"required_movement_radius: 0.5\n",
                                     b"required_movement_radius: 0.2\n"), goal60.params30(200))
        self.assertNotEqual(old, goal60.params30(200))
        for progress in (500, 200):
            self.assertIn("simulate", goal60.runner30(progress).co_names)
        with self.assertRaises(ValueError):
            goal60.params30(0)
        with self.assertRaises(ValueError):
            goal60.launch(Path("not-created"), 50, 200)
        with self.assertRaises(ValueError):
            goal60.launch(Path("not-created"), 30, 400)


@unittest.skipIf(audit is None, "Source ROS 2 Jazzy to verify Nav2 evidence")
class LoopEvidence(unittest.TestCase):
    def test_axis_inversion_rejects_unlimited_and_fractional_cps(self):
        for velocity in (.1, .041):
            with self.assertRaisesRegex(ValueError, "invalid track"):
                loop.axis_peak(np.array([[0., velocity, 0., 0., 0., 0., 0.]]))

    def test_gate_must_match_transformation_and_keep_terminal_zero(self):
        root = loop.HERE/"run1"
        saved = audit.original.read(root/"timeline.json")
        received = audit.original.read(root/"gazebo_command.json")
        trial = audit.original.read(root/"run.json")
        expected = audit.expected_dv1_output(saved)
        self.assertNotEqual(saved, expected)
        self.assertEqual(saved, audit.original.read(root/"timeline.json"))
        audit.original.clocks(expected, received, trial)
        # Even if all three transport records agree, bypassing the DV1 conversion
        # or moving after the result must fail the archived output gate check.
        for kind in ("out_forward", "out_result"):
            rows = json.loads(json.dumps(expected))
            gz = [row.copy() for row in received]
            out = [r for r in rows if r["kind"].startswith("out_")]
            i = next(i for i, r in enumerate(out) if r["kind"] == kind)
            final = [r for r in rows if r["kind"] == "final"]
            out[i]["value"][0] = final[i]["value"][0] = gz[i][1] = .1
            with self.assertRaises(AssertionError):
                audit.original.clocks(rows, gz, trial)

    def test_progress_failure_never_counts_as_arrival(self):
        root = loop.HERE/"progress500"
        saved = audit.original.read(root/"run.json")
        with self.assertRaisesRegex(ValueError, "did not finish normally"):
            audit.request_check(root, saved, goal60.goal())
        audit.request_check(root, saved, goal60.goal(), progress_abort=True)
        with self.assertRaisesRegex(ValueError, "progress checker"):
            audit.contract(root, saved, {}, 30, dv1_progress_mm=200)

    def test_reproduces_all_saved_comparisons(self):
        results = loop.comparison(loop.HERE)
        self.assertEqual(results, audit.original.read(loop.HERE/"summary.json"))
        self.assertEqual(loop.render(loop.HERE, results), (loop.HERE/"compare.html").read_text())
        self.assertEqual(results["progress500"]["code"], 105)
        self.assertEqual(results["dv1"]["stats"]["success"], 3)
        self.assertEqual(results["dv1"]["stats"]["within_30mm"], 3)
        for trial in [results["progress500"], *results["dv1"]["trials"]]:
            self.assertEqual(trial["axis_peak_cps"], [500, 500])
            self.assertEqual(trial["clocks"]["post_gazebo_nonzero"], 0)
            self.assertGreater(trial["stop"]["stop_samples"], 50)
