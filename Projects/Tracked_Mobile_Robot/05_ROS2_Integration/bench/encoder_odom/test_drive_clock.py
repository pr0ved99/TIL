"""Hardware-free checks for the December DV1 odometry and timestamp audit."""
import math
import unittest

from drive_clock import Sample, cases, compare_gyro, continuous, replay


class ClockRules(unittest.TestCase):
    def test_wrap_is_consecutive(self):
        continuous([Sample(10, 255, ()), Sample(109, 0, ())], 256, 0, 150)

    def test_refuse_missing_or_reversed_samples(self):
        for new in (Sample(107, 10, ()), Sample(107, 8, ()), Sample(8, 9, ()), Sample(202, 9, ())):
            with self.subTest(new=new), self.assertRaises(ValueError):
                continuous([Sample(8, 8, ()), new], 256, 0, 225)

    def test_same_timestamp_does_not_hide_a_change(self):
        a, b = Sample(5, 1, (0, 1, 0)), Sample(105, 2, (1, 2, 3))
        self.assertEqual(compare_gyro([a, b], [b]), [a])
        for bad in ([b, a], [a, a], [Sample(5, 1, (0, 0, 0))], [Sample(5, 2, a.values)]):
            with self.subTest(rows=bad), self.assertRaises(ValueError):
                compare_gyro([a, b], bad)


class SavedDrives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {args[0]: replay(*args) for args in cases()}
        cls.rows = [r["summary"] for r in cls.runs.values()]

    def test_window_coverage(self):
        self.assertEqual(len(self.runs), 17)
        self.assertEqual(sum(r["wheel_n"] for r in self.rows), 520)
        self.assertEqual(sum(r["gyro_n"] for r in self.rows), 515)
        self.assertLessEqual(max(r["tel_max_age_ms"] for r in self.rows), 5)
        for r in self.rows:
            self.assertAlmostEqual(r["wheel_deg"], math.degrees(
                (r["right_ct"]-r["left_ct"])*1687/19500/233), places=5)
            self.assertEqual(r["gyro_wifi_deg"] is None, r["run"] == "ros2_turn_04")

    def test_video_anchors(self):
        straight = self.runs["straight"]["summary"]
        self.assertEqual((straight["left_ct"], straight["right_ct"]), (493, 495))
        self.assertAlmostEqual(straight["forward_mm"], 42.737333, places=5)
        self.assertLess(abs(straight["video_forward_mm"]-straight["forward_mm"]), 0.05)
        pivot = self.runs["pivot_3772543110"]["summary"]
        self.assertAlmostEqual(pivot["video_deg"], -38.9794)
        self.assertAlmostEqual(pivot["gyro_usb_deg"], -39.1784, places=4)
        self.assertGreater(pivot["video_shift_mm"] - math.hypot(pivot["x_mm"], pivot["y_mm"]), 12)

    def test_control_link_and_independent_samples(self):
        rows = [s for s in self.rows if s["socket"]]
        self.assertEqual(sum(s["socket"] == "continuous" for s in rows), 6)
        self.assertEqual(sum(s["socket_frames"] for s in rows), 278)
        r = self.runs["ros2_turn_04"]
        self.assertEqual(r["summary"]["socket"], "gyro: discontinuity")
        self.assertEqual((r["summary"]["gyro_max_ms"], r["summary"]["wifi_gyro_max_ms"]), (101, 300))
        self.assertEqual([(ms, seq) for ms, _, seen, seq in r["gyro"] if not seen],
                         [(0, 166), (500, 171), (600, 172), (1201, 178)])
        self.assertAlmostEqual(r["summary"]["gyro_usb_deg"], -35.0953, places=4)

    def test_both_usb_inputs_cover_the_recorded_motion(self):
        self.assertEqual(sum(r["usb_enc_n"] for r in self.rows), 514)
        self.assertLess(max(r["usb_wheel_xy_gap_mm"] for r in self.rows), 0.2)
        failed = self.runs["ros2_turn_04"]["summary"]
        self.assertLess(failed["socket_checked"], failed["socket_frames"])

    def test_zero_and_movement_are_net_changes(self):
        # Right count was +1 before the ninth run. The final absolute count was -110.
        r = self.runs["ros2_turn_09"]["summary"]
        self.assertEqual((r["left_ct"], r["right_ct"]), (112, -111))
        self.assertLess(r["socket_last_tel_rel_off_ms"], 0)
        self.assertGreater(self.runs["ros2_turn_09"]["wheel"][-1][0], r["duration_ms"]+500)
        r = self.runs["ros2_turn_07"]
        self.assertLess(min(deg for _, deg in r["wheel"]), -1)
        self.assertLess(abs(r["summary"]["wheel_deg"]), 0.3)

    def test_two_second_group(self):
        group = [r for r in self.rows if r["duration_ms"] == 2000 and r["source"].startswith(
            ("ros2_", "browser_"))]
        self.assertEqual(len(group), 7)
        for r in group:
            self.assertLess(r["wheel_deg"], r["gyro_usb_deg"])
            self.assertLess(r["gyro_usb_deg"], 0)
            self.assertLess(abs(r["gyro_usb_pc_deg"]-r["gyro_usb_deg"]), .08)
