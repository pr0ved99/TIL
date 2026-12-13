"""PC-only tests. No network connections or ROS graph required."""
from datetime import datetime, timedelta, timezone
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_wifi_samples import status
from wheel_odom import PROJECT
from wifi_motion import CaptureTiming, Motion, address, offline, pc_time_ns
from wifi_samples import U32
from wifi_stationary import Stationary


LOGS = PROJECT / "assets/logs/sensor_design"
START = datetime(2026, 12, 13, tzinfo=timezone.utc)


def sample(ms, seq, left, right, **changes):
    s = status(ms, seq, left)
    s.update(right_count=str(right), state="ARMED", vx_mmps=0, w_mradps=0)
    s.update(changes)
    return dict(pc_time=(START + timedelta(milliseconds=ms)).isoformat(),
                elapsed_ms=ms + 63, status=s)


def apply(run, row):
    return dict(run.process(row, pc_time_ns(row)))


class CaptureTimingTests(unittest.TestCase):
    def test_active_timer_during_silence(self):
        timing = CaptureTiming(0)
        for step in range(1, 81):
            timing.tick(step * 5_000_000)
        timing.control += 1
        self.assertEqual(timing.sample(402_000_000),
                         dict(max_loop_gap_ms=5, ticks=80, control_frames=1))
        self.assertEqual(timing.sample(402_200_000),
                         dict(max_loop_gap_ms=.2, ticks=0, control_frames=0))

    def test_stalled_loop_including_trailing_interval(self):
        timing = CaptureTiming(0)
        timing.tick(5_000_000)
        self.assertEqual(timing.sample(405_000_000)["max_loop_gap_ms"], 400)
        timing.tick(755_000_000)
        timing.tick(760_000_000)
        self.assertEqual(timing.sample(765_000_000)["max_loop_gap_ms"], 350)


class MotionTests(unittest.TestCase):
    def setUp(self):
        self.run = Motion()
        self.first = sample(0, 0, 100, 200)
        self.assertFalse(apply(self.run, self.first))

    def test_direction_scale_and_gyro(self):
        row = sample(100, 1, 101, 201, state="DISARMED", vx_mmps=-200)
        row["status"]["gyro"]["z_mrad_s"] = 500
        output = apply(self.run, row)
        self.assertEqual(set(output), {"/wheel/odom", "/imu/data", "/joint_states"})
        wheel = output["/wheel/odom"]
        self.assertAlmostEqual(wheel.twist.twist.linear.x, (1687 / 19500) / 1000 / .1)
        self.assertAlmostEqual(output["/imu/data"].angular_velocity.z, .5)
        self.assertEqual(output["/imu/data"].header.stamp, wheel.header.stamp)
        self.assertFalse(apply(self.run, row))
        back = apply(self.run, sample(200, 2, 100, 200))
        self.assertLess(back["/wheel/odom"].twist.twist.linear.x, 0)
        self.assertAlmostEqual(self.run.model.x, 0)
        turn = apply(self.run, sample(300, 3, 99, 201))
        self.assertGreater(turn["/wheel/odom"].twist.twist.angular.z, 0)
        self.assertEqual(turn["/wheel/odom"].twist.twist.linear.x, 0)

    def test_timeout_is_terminal_and_a_new_run_rebases(self):
        self.run.watchdog(313)
        with self.assertRaisesRegex(ValueError, "not updated"):
            self.run.watchdog(313.01)
        row = sample(350, 1, 3000, 4000)
        with self.assertRaisesRegex(ValueError, "Run ended"):
            apply(self.run, row)
        new = Motion()
        self.assertFalse(apply(new, row))
        apply(new, sample(450, 2, 3001, 4001))
        self.assertEqual(new.report()["delta_counts"], [1, 1])

    def test_a_frozen_gyro_is_not_renewed_by_wheels(self):
        for i in (1, 2):
            frozen = dict(self.first["status"]["gyro"], age_ms=i*100)
            output = apply(self.run, sample(i*100, i, i+100, i+200, gyro=frozen))
            self.assertNotIn("/imu/data", output)
        with self.assertRaisesRegex(ValueError, "gyro not updated"):
            self.run.watchdog(314)

    def test_reject_bad_pair_before_count_update(self):
        for bad in (dict(gyro=None), dict(encoder_valid=False), dict(stm_stale=True),
                    dict(boot_id=2), dict(stm_age_ms=251), dict(tel_count=4),
                    dict(left_count="1.5"), dict(source="ESP_ONLY")):
            with self.subTest(bad=bad):
                run = Motion()
                apply(run, self.first)
                with self.assertRaises(ValueError):
                    apply(run, sample(100, 1, 111, 211, **bad))
                self.assertEqual(run.report()["delta_counts"], [0, 0])

    def test_real_delayed_gyro_keeps_sequence_and_pauses_output(self):
        path = LOGS / "2026-12-14_sensor_link_18/run03/status.ndjson.gz"
        with gzip.open(path, "rt") as source:
            rows = list(map(json.loads, source))[-4:]
        run = Motion()
        for r in rows[:2]:
            apply(run, r)
        self.assertTrue(run.output_ready(rows[0]["elapsed_ms"] + 250))
        self.assertFalse(run.output_ready(rows[0]["elapsed_ms"] + 250.02))
        self.assertIn("/imu/data", apply(run, rows[2]))
        self.assertEqual(run.resume_ns, pc_time_ns(rows[2]))
        self.assertTrue(run.output_ready(rows[2]["elapsed_ms"]))
        self.assertIn("/imu/data", apply(run, rows[3]))
        self.assertEqual(run.model.left_count, 0)
        self.assertEqual(run.model.right_count, 0)

    def test_overdue_gyro_repeat_or_gap_ends_run(self):
        for mode in ("repeat", "skip", "missing"):
            run = Motion()
            apply(run, self.first)
            apply(run, sample(100, 1, 101, 201,
                              gyro=dict(self.first["status"]["gyro"], age_ms=100)))
            self.assertFalse(run.output_ready(314))
            gyro = dict(self.first["status"]["gyro"], age_ms=251)
            if mode == "skip":
                gyro.update(rx_ms=200, seq=2, age_ms=51)
            elif mode == "missing":
                gyro = None
            with self.assertRaises(ValueError):
                apply(run, sample(251, 2, 105, 205, gyro=gyro))
            self.assertTrue(run.failed)
            self.assertEqual(run.model.left_count, 1)

    def test_transport_silence_cannot_be_bridged(self):
        with self.assertRaisesRegex(ValueError, "not updated"):
            self.run.output_ready(314)
        with self.assertRaisesRegex(ValueError, "Run ended"):
            apply(self.run, sample(253, 1, 101, 201))

    def test_actual_status_burst_never_restarts_output(self):
        path = LOGS / "2026-12-14_sensor_link_18/run04/status.ndjson.gz"
        with gzip.open(path, "rt") as source:
            rows = list(map(json.loads, source))
        run = Motion()
        for row in rows[:-4]:
            apply(run, row)
        self.assertGreater(rows[-4]["elapsed_ms"] - rows[-5]["elapsed_ms"], 300)
        with self.assertRaisesRegex(ValueError, "not updated"):
            apply(run, rows[-4])
        for row in rows[-3:]:
            with self.assertRaisesRegex(ValueError, "Run ended"):
                apply(run, row)
        self.assertEqual(run.stats["wheel"]["publish"], 391)
        self.assertEqual(run.stats["gyro"]["publish"], 390)

    def test_gyro_gap_and_stm_restart(self):
        row = sample(100, 1, 101, 201)
        row["status"]["gyro"]["seq"] = 5
        with self.assertRaisesRegex(ValueError, "gyro: discontinuity"):
            apply(self.run, row)
        self.assertEqual(self.run.model.left_count, 0)
        run = Motion()
        apply(run, sample(1100, 11, 0, 0))
        with self.assertRaisesRegex(ValueError, "restart"):
            apply(run, sample(1200, 12, 999, 999, stm_t_ms=1, encoder_t_ms=1))

    def test_wrap_is_not_a_restart(self):
        run = Motion()
        apply(run, sample(U32-40, U32-1, 10, 20))
        row = sample(U32+60, 0, 11, 21, stm_t_ms=60, encoder_t_ms=60)
        row["status"]["gyro"]["rx_ms"] = 60
        apply(run, row)
        self.assertEqual(run.report()["delta_counts"], [1, 1])

    def test_clock_step_and_delay(self):
        for delay, offset in ((251, 0), (0, 30), (-3, 0)):
            run = Motion()
            apply(run, self.first)
            row = sample(100, 1, 101, 201)
            row["elapsed_ms"] += offset
            with self.assertRaisesRegex(ValueError, "PC"):
                run.process(row, pc_time_ns(row) + delay*10**6)

    def test_address_is_only_private_or_explicit_loopback(self):
        with TemporaryDirectory() as root:
            p = Path(root) / "host"
            for bad in ("example.org", "192.0.2.1", "127.0.0.1", "10.0.0.2:8080",
                        "127.0.0.1:80", "127.0.0.1:5000/other"):
                p.write_text(bad)
                with self.assertRaises(ValueError):
                    address(p)
            p.write_text("127.0.0.1:51000")
            self.assertEqual(address(p), "ws://127.0.0.1:51000/ws")

    def test_real_recordings(self):
        for name, source, n, g, counts in (
                ("11", "status", 649, 649, [599, 12020]),
                ("15", "observed", 1580, 1577, [-2336, 3357]),
                ("16", "run01/status", 351, 351, [0, 0])):
            path = LOGS / f"2026-12-13_sensor_link_{name}/{source}.ndjson.gz"
            report = offline(path)
            self.assertEqual(report["decisions"]["wheel"]["publish"], n)
            self.assertEqual(report["decisions"]["gyro"]["publish"], g)
            self.assertEqual(report["delta_counts"], counts)

    def test_stationary_bench_still_rejects_motion(self):
        path = LOGS / "2026-12-13_sensor_link_16/run01/status.ndjson.gz"
        with gzip.open(path) as f:
            a, b = json.loads(next(f)), json.loads(next(f))
        run = Stationary()
        apply(run, a)
        b["status"]["left_count"] = "1"
        with self.assertRaisesRegex(ValueError, "Stationary"):
            apply(run, b)


if __name__ == "__main__":
    unittest.main()
