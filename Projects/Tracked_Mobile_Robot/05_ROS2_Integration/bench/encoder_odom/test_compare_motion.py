"""Local ROS message replay and regression checks using the saved TRK183 trials."""
from copy import deepcopy
import math
import unittest

from compare_motion import gyro_trace, replay, recordings


class MotionComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = {case[0]: case for case in recordings()}
        cls.runs = {name: replay(*case) for name, case in cls.src.items()}

    def test_stamp_integral(self):
        # Constant 2 mrad/s offset, then a triangle with height 1 rad/s.
        trace, raw, bias = gyro_trace([(0, .002), (99, .002), (201, .002),
                                      (300, 1.002), (400, .002)], 400)
        self.assertAlmostEqual(bias, 2)
        self.assertAlmostEqual(trace[-1][1], math.degrees(.0995))
        self.assertAlmostEqual(raw, math.degrees(.1003))

    def test_no_interpolation_over_gap(self):
        with self.assertRaisesRegex(ValueError, "clock gap"):
            gyro_trace([(0, 0), (100, 0), (200, 0), (400, 1)], 400)

    def test_fixed_ff(self):
        r = self.runs["pi_fixed15_right"]
        s = r["summary"]
        self.assertEqual((len(r["odom"]), len(r["imu"])), (31, 31))
        self.assertEqual((s["left_ct"], s["right_ct"]), (890, -858))
        self.assertAlmostEqual(s["enc_deg"], -37.187, places=3)
        self.assertAlmostEqual(s["gyro_deg"], -35.926, places=3)
        self.assertAlmostEqual(s["x_mm"], 1.322, places=3)
        self.assertAlmostEqual(s["y_mm"], -.333, places=3)

    def test_reference_videos_are_endpoint_only(self):
        for name, expected, gaps in [("142", 152.738, 6), ("143", 153.993, 15)]:
            s = self.runs[name]["summary"]
            self.assertEqual(s["tel_breaks"], gaps)
            self.assertIsNone(s["x_mm"])
            self.assertFalse(self.runs[name]["odom"])
            self.assertAlmostEqual(s["mean_track_mm"], expected, places=3)
            self.assertLess(abs(s["mean_track_mm"] - s["video_forward_mm"]), 1)

    def test_series(self):
        r = [x["summary"] for x in self.runs.values()]
        self.assertEqual(len(r), 21)
        self.assertEqual(sum(s["wire_checked"] for s in r), 9)
        turns = [s for s in r if s["surface"] == "carpet" and s["directions"] != "FF"]
        self.assertEqual(len(turns), 18)
        self.assertTrue(all(s["gyro_deg"] * s["enc_deg"] > 0 for s in turns))
        self.assertEqual(sum(abs(s["enc_deg"]) >= 80 for s in turns), 8)
        self.assertEqual(self.runs["R04"]["summary"]["surface"], "carpet")

    def test_off_ground_is_not_chassis_rotation(self):
        air = self.runs["wifi_air_pivot_12"]["summary"]
        self.assertEqual(air["surface"], "air")
        self.assertGreater(abs(air["enc_deg"]), 80)
        self.assertLess(abs(air["gyro_deg"]), 1)

    def mutated(self):
        data = deepcopy(self.src["R01"][1])
        return data, [e["data"] for e in data["events"] if e["kind"] == "status"]

    def test_restart(self):
        data, rows = self.mutated()
        rows[20]["pair41"]["stm"] += 1
        with self.assertRaisesRegex(ValueError, "STM reboot"):
            replay("R01", data)

    def test_bad_sequence(self):
        for key in ("gyro", "wheel"):
            data, rows = self.mutated()
            if key == "gyro":
                rows[20]["gyro"]["seq"] ^= 4
            else:
                rows[20]["tel_count"] += 5
            with self.assertRaisesRegex(ValueError, key):
                replay("R01", data)

    def test_unsettled(self):
        data, _ = self.mutated()
        data["stopConfirmed"] = False
        with self.assertRaisesRegex(ValueError, "stop"):
            replay("R01", data)


if __name__ == "__main__":
    unittest.main()
