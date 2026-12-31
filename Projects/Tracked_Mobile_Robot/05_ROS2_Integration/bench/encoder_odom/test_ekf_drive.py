"""In-process Jazzy replay of stored messages, with no serial or command connections."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import ekf_drive as ek
from live_odom import BENCH_GYRO_STD, BENCH_VX_STD, Sample as Counter
from wifi_samples import Sample


class InputTests(unittest.TestCase):
    def setUp(self):
        self.enc = [(Counter(i, i*100, 100-i, i), 2000+i*100) for i in range(3)]
        self.gyro = [(Sample(i*100+10, i, (0, 0, -125)), 2014+i*100) for i in range(3)]

    def test_original_payload_and_constant_shift(self):
        model, events = ek.packets(self.enc, self.gyro, 100)
        self.assertEqual((model.left_count, model.right_count), (2, 2))
        self.assertEqual([e[0] for e in events], [-86, 0, 14, 100, 114])
        imu, odom = events[0][2], events[1][2]
        self.assertEqual(ek.stamp_ns(imu), (ek.EPOCH_MS-90)*10**6)
        self.assertEqual(imu.angular_velocity.z, -0.125)
        self.assertEqual(imu.angular_velocity_covariance[8], BENCH_GYRO_STD**2)
        self.assertEqual(odom.twist.covariance[0], BENCH_VX_STD**2)
        self.assertAlmostEqual(odom.twist.twist.linear.x, model.metres_per_count/0.1)

    def test_bad_clocks(self):
        for ms in (2100, 2300):
            gyro = self.gyro.copy()
            gyro[1] = (gyro[1][0], ms)
            with self.assertRaises(ValueError):
                ek.packets(self.enc, gyro, 100)

    def test_invalid_output(self):
        for bad in ("test 0 0 1 2 0 0 0", "test 0 0 1 0 nan 0 0",
                    "test 0 0 1 1 0 0 0\ntest 0 0 1 0 0 0 0"):
            with self.assertRaises(ValueError):
                ek.parse(bad)
        with self.assertRaises(ValueError):
            ek.summarize({"example": {}}, {})


class JazzyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as tmp:
            subprocess.run(["cmake", "-S", ek.HERE/"ekf_replay", "-B", tmp,
                            "-DCMAKE_BUILD_TYPE=Release"], check=True)
            subprocess.run(["cmake", "--build", tmp], check=True)
            data, refs = ek.inputs()
            # With identical sample and receipt stamps, every prediction must match.
            zero_lag = []
            for i in range(-7, 18):
                for key, offset in (("W", 0), ("G", 30)):
                    ms = i*100+offset
                    stamp = (ms+ek.EPOCH_MS)*10**6
                    if key == "W":
                        d = ek.Decision("publish", increment=(15, 15, 0.1))
                        _, packet = next(ek.messages(ek.WheelOdometry(), "wheel", d, stamp))
                    else:
                        d = ek.Decision("publish", sample=Sample(ms, i+7, (0, 0, -200)))
                        _, packet = next(ek.messages(None, "gyro", d, stamp))
                    zero_lag.append((ms, key, packet))
            control = ek.encode("equal", 1000, ek.imu_height(), zero_lag)
            parsed = ek.parse(ek.execute(Path(tmp)/"replay", data+control))
            cls.equal = [(parsed.pop(("equal", 0, p)), parsed.pop(("equal", 1, p))) for p in ek.PHASES]
            runs, cls.pairs = ek.summarize(refs, parsed)
            cls.rows = {r["summary"]["run"]: r["summary"] for r in runs}

    def test_control(self):
        for a, b in self.equal:
            self.assertEqual(a, b)
            self.assertGreater(a[-1][2], 20)
            self.assertLess(a[-1][4], -20)

    def test_fresh_filter(self):
        # Zero process noise after resetting an instance hid all translation.
        straight = [r for r in self.pairs if r["run"] == "straight"]
        for p in straight:
            for k in ("stm", "pc"):
                self.assertAlmostEqual(p[k+"_x_mm"], 42.7, delta=1)
                self.assertLess(abs(p[k+"_y_mm"]), 1)

    def test_movement_and_phase_coverage(self):
        self.assertEqual(len(self.rows), 17)
        self.assertEqual(len(self.pairs), 170)
        self.assertEqual(sum(r["wheel_n"] for r in self.rows.values()), 497)
        self.assertEqual(sum(r["imu_n"] for r in self.rows.values()), 515)
        self.assertEqual(self.rows["ros2_turn_04"]["imu_n"], 36)
        self.assertLess(self.rows["ros2_turn_09"]["stm_yaw_deg"], -4)
        self.assertAlmostEqual(self.rows["ros2_turn_05"]["stm_yaw_deg"], -35.15, delta=.1)

    def test_header_sensitivity(self):
        self.assertAlmostEqual(max(p["end_yaw_deg"] for p in self.pairs), .1781, delta=.005)
        self.assertAlmostEqual(max(p["end_xy_mm"] for p in self.pairs), .00975, delta=.002)
        self.assertLess(max(p["peak_yaw_deg"] for p in self.pairs), .25)
        self.assertLess(max(p["peak_xy_mm"] for p in self.pairs), .07)

    def test_pivot_video_discrepancy_survives_both_clocks(self):
        s = self.rows["pivot_3772543110"]
        for k in ("stm", "pc"):
            self.assertGreater(s["video_shift_mm"] - s[k+"_shift_mm"], 12)
            self.assertLess(abs(s["video_deg"]-s[k+"_yaw_deg"]), .5)

    def test_separate_lidar_session(self):
        s = ek.scan_timing()
        self.assertEqual(s["scans"], 1348)
        self.assertEqual(s["scans"], s["bracketed"])
        self.assertEqual(s["odom_tf_pairs"], 4235)
        self.assertAlmostEqual(s["max_nearest_ms"], 16.481, places=3)
