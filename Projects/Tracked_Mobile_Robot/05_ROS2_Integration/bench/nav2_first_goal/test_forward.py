"""Offline checks for the #103 forward-only PC controller."""
import unittest
from itertools import product
from math import inf, nan

from forward_pair import ANCHORS, ForwardPI, scale_targets
from pair_pi import PairPI, ZERO, integer_goals
from replay_forward import (LOG, SOURCE, curves, events, hold_profile, phases,
                            project, read, simulate, TAUS, DELAYS)


class ForwardTests(unittest.TestCase):
    def test_new_and_existing_anchors(self):
        row = next(r for r in read(LOG/"2026-12-16_sensor_link_66/fits.csv")
                   if (r["direction"], r["series"], r["fit"]) == ("F", "base", "all"))
        unrounded_pm = (230-float(row["intercept"]))/float(row["slope"])
        self.assertTrue(60 < unrounded_pm < 79)
        self.assertEqual(round(unrounded_pm*1000), ForwardPI.bias(230))
        self.assertEqual([ForwardPI.bias(x) for x, y in ANCHORS], [y for x, y in ANCHORS])
        for goal in range(280, 321):
            self.assertEqual(ForwardPI.bias(goal), PairPI.bias(goal))
        for goal in range(230, 500):
            self.assertLess(ForwardPI.bias(goal), ForwardPI.bias(goal+1))

    def test_rounding_and_rejections(self):
        for x in [229.5, 229.56391975, 230, 280, 320, 500]:
            self.assertTrue(ForwardPI.accepts((x, 500)))
        self.assertEqual(integer_goals((500,229.5)), (500,230))
        for x in [0.1, 229.4999, -230, 500.01, nan, inf, -inf]:
            ctrl = ForwardPI()
            ctrl.receive(0, 0, (500, x))
            self.assertEqual(ctrl.closed, "outside_band")
        for x in (nan, inf, -1):
            with self.assertRaises(ValueError):
                scale_targets(x, 500)
        self.assertEqual(scale_targets(0, 0), ZERO)
        self.assertEqual(scale_targets(1000, 460), (500, 230))
        ctrl = ForwardPI()
        ctrl.receive(0, 0, (500, 499.6))
        self.assertEqual(ctrl.closed, "turn_resolution")

    def test_separate_targets_and_integrals(self):
        a, b = ForwardPI(), ForwardPI()
        for k in range(15):
            t = 100*k
            a.receive(t, t, (500, 230))
            b.receive(t, t, (230, 500))
            self.assertEqual(a.update(t, (510, 220)), b.update(t, (220, 510))[::-1])
            self.assertEqual(a.integral, b.integral[::-1])
            self.assertEqual(a.integral, (-200000*(k+1), 200000*(k+1)))
        c = ForwardPI()
        c.receive(0, 0, (500, 230))
        self.assertEqual(c.update(0, (500, 500)), (90, 29))
        self.assertEqual(c.integral, (0, -5400000))

    def test_stop_and_no_restart(self):
        for pair, dt, reason in [((500,0),100,"lost_motion"), ((-10,230),100,"direction"),
                                 ((500,230),99,"sample"), ((500,230),121,"feedback_gap"),
                                 ((500,230),150,"expired")]:
            c = ForwardPI()
            c.receive(0, 0, (500, 230))
            c.update(0, (520, 240))
            self.assertEqual(c.update(dt, pair), ZERO)
            self.assertEqual(c.closed, reason)
            self.assertEqual(c.integral, ZERO)
            c.receive(200, 200, (500, 230))
            self.assertEqual(c.update(200, (500, 230)), ZERO)

    def test_update_limits(self):
        c = ForwardPI()
        c.receive(0, 0, (500, 230))
        self.assertEqual(c.update(0, (300, 230)), (100, 61))
        self.assertEqual(c.integral, ZERO)
        c.receive(80, 80, (500, 280))
        self.assertEqual(c.integral, ZERO)
        c.receive(90, 90, (0, 280))
        self.assertEqual(c.pm, (0, 61))
        c.receive(95, 95, (500, 280))
        self.assertEqual(c.closed, "restart_required")
        self.assertEqual(c.pm, ZERO)

    def test_all_cmd_intervals(self):
        rows = project("arrive", events(SOURCE/"arrive"))
        offsets = phases(rows)
        self.assertEqual(sum(r["low_ticks"] for r in offsets), 630)
        self.assertEqual(sum(r["ticks"] for r in offsets), 13850)
        self.assertEqual(sum(r["applied_169"] for r in offsets), 80)
        self.assertEqual(sum(r["clipped_straight"] for r in rows), 161)
        self.assertTrue(all(r["goal_L"]!=r["goal_R"] for r in rows))
        self.assertEqual([r["number"] for r in rows if r["below280"]],
                         [163,164,165,167,168,169,170,172])

    def test_sensitivity_and_no_extrapolation(self):
        for name, model in curves().items():
            for tau, delay, goal in product(TAUS, DELAYS, [320, 230]):
                result, trace = simulate("hold", hold_profile(goal, 15), model, 4700,
                                         "end", tau, delay)
                limited = goal==230 and name=="bothF"
                self.assertEqual(result["reason"], "outside_model" if limited else "end")
                self.assertEqual(trace[-1]["in_model"], int(not limited))
                self.assertTrue(all(r["in_model"] for r in trace[:-1]))
                self.assertEqual((result["final_L"], result["final_R"]), ZERO)


if __name__=="__main__":
    unittest.main(verbosity=2)
