"""PC-only regression checks using stored USB-power and C1-power records."""
from copy import deepcopy
from datetime import datetime
import gzip
import json
import sys
import unittest

from run_stationary import HERE, ROS
sys.path.insert(0, str(ROS / "bench/encoder_odom"))
from wifi_stationary import Stationary


def beginning(run):
    with gzip.open(HERE / run / "status.ndjson.gz", "rt") as f:
        return [json.loads(next(f)) for _ in range(8)]


def consume(bridge, row, delay_ms=0):
    ns = round(datetime.fromisoformat(row["pc_time"]).timestamp() * 1e9)
    return bridge.process(row, ns + delay_ms * 1_000_000)


class StationaryTest(unittest.TestCase):
    def test_observed_counts_on_either_side_of_switch(self):
        names = ["first_status", "pre_scan", "after_off", "after_battery_removed"]
        snapshots = [json.loads((HERE / (n + ".json")).read_text())["response"] for n in names]
        self.assertEqual(len({s["boot_id"] for s in snapshots}), 1)
        self.assertEqual([(int(s["left_count"]), int(s["right_count"])) for s in snapshots],
                         [(0, 0), (-1, -1), (0, 0), (0, 0)])
        self.assertTrue(all(s["encoder_valid"] and not s["battery_available"]
                            and s["batt_mv"] is None for s in snapshots))

    def test_rebase_each_session(self):
        for name in ("run01", "run02", "run03"):
            rows, run = beginning(name), Stationary()
            self.assertFalse(consume(run, rows[0]))
            wheels = [msg for row in rows[1:] for t, msg in consume(run, row) if t == "/wheel/odom"]
            self.assertTrue(wheels)
            for m in wheels:
                self.assertEqual(m.twist.twist.linear.x, 0.)
                self.assertEqual(m.pose.pose.position.x, 0.)

    def test_mid_run_change_aborts_stationary_bench(self):
        # Inject changes into the same session. No live power-edge samples were captured.
        for change in [dict(left_count="-1", right_count="-1"), dict(err=2), dict(drop=1),
                       dict(state="DISARMED"), dict(encoder_arm_valid=True), dict(right_pwm=1)]:
            rows, run = beginning("run02"), Stationary()
            consume(run, rows[0])
            rows[1]["status"].update(change)
            with self.assertRaisesRegex(ValueError, "Stationary"):
                consume(run, rows[1])

    def test_timestamp_guards(self):
        rows = beginning("run03")
        run = Stationary()
        consume(run, rows[0])
        with self.assertRaisesRegex(ValueError, "pipeline"):
            consume(run, rows[1], 251)
        bad = deepcopy(rows[1])
        bad["elapsed_ms"] += 1000
        with self.assertRaisesRegex(ValueError, "clock"):
            consume(run, bad)


if __name__ == "__main__":
    unittest.main()
