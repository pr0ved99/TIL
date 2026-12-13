"""Read the 35 s stationary WebSocket observer on stdin. No robot command output."""
import argparse
from collections import Counter
from datetime import datetime
import gzip
import json
from pathlib import Path
import sys
import time

import rclpy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu, JointState

from wheel_odom import WheelOdometry
from wifi_replay import messages
from wifi_samples import HOLD_MS, Receiver


class Stationary:
    """Short stationary runs only. Fail closed if the bench state changes."""
    def __init__(self):
        self.receiver = Receiver()
        self.model = WheelOdometry()
        self.first = None
        self.origin = None
        self.offset = None
        self.last = {}
        self.counts = {"wheel": Counter(), "gyro": Counter()}
        self.ages = {"wheel": [], "gyro": []}

    def process(self, row, now_ns):
        elapsed, s = row["elapsed_ms"], row["status"]
        pc_ns = round(datetime.fromisoformat(row["pc_time"]).timestamp() * 1e9)
        if self.origin is None:
            self.origin = pc_ns
        if abs((pc_ns - self.origin) / 1e6 - elapsed) > 25:
            raise ValueError("Host wall clock step")
        delay = (now_ns - pc_ns) / 1e6
        if not -2 <= delay <= HOLD_MS:
            raise ValueError("Observer pipeline behind or clock mismatch")
        state = tuple(s[k] for k in ("boot_id", "left_count", "right_count", "drop", "err"))
        if self.first is None:
            self.first = state
        if (self.first != state or s["encoder_valid"] is not True or
                s["encoder_arm_valid"] is not False or s["state"] != "FAULT" or
                s["reason"] != "ESTOP_ACTIVE" or
                any(s[k] != 0 for k in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps",
                                         "left_cps", "right_cps"))):
            raise ValueError("Stationary bench state or counters changed")

        r = self.receiver
        wheel, gyro = r.feed(elapsed, s)
        if r.epoch != 1 or wheel.reason == "link_down":
            raise ValueError("Link or STM clock changed")
        # Bound STM -> ESP by reception of either stream. Both share one clock.
        # Track the lowest observed offset for this short session, including drift.
        upper = r.up - s["stm_age_ms"] - r.stm
        if gyro.sample is not None:
            upper = min(upper, r.up - s["gyro"]["age_ms"] - gyro.sample.ms)
        self.offset = upper if self.offset is None else min(self.offset, upper)
        result = []
        for name, decision in (("wheel", wheel), ("gyro", gyro)):
            self.counts[name][decision.reason] += 1
            if decision.reason != "publish":
                continue
            ns = self.origin + round((decision.sample.ms + self.offset + r.floor) * 1e6)
            age = (now_ns - ns) / 1e6
            if not -2 <= age <= HOLD_MS or ns <= self.last.get(name, 0):
                raise ValueError("Invalid projected ROS time")
            self.last[name] = ns
            self.ages[name].append(round(age, 3))
            result.extend(messages(self.model, name, decision, ns))
        return result

    def summary(self):
        if not all(self.ages.values()):
            raise ValueError("No measurements for one or both streams")
        return dict(decisions=self.counts, drop=self.first[3], err=self.first[4],
                    projected_age_ms={k: [min(v), max(v)] for k, v in self.ages.items()})


def offline(path):
    run = Stationary()
    with gzip.open(path, "rt") as src:
        for row in map(json.loads, src):
            run.process(row, round(datetime.fromisoformat(row["pc_time"]).timestamp() * 1e9))
    return run.summary()


def live():
    run = Stationary()
    rclpy.init(args=[])
    node = rclpy.create_node("wifi_stationary")
    pubs = {name: node.create_publisher(cls, name, 10)
            for name, cls in [("/wheel/odom", Odometry), ("/imu/data", Imu),
                              ("/joint_states", JointState)]}
    try:
        deadline = time.monotonic() + 10
        while not all(p.get_subscription_count() for p in pubs.values()):
            if time.monotonic() >= deadline:
                raise RuntimeError("Start the EKF and robot_state_publisher before the observer")
            rclpy.spin_once(node, timeout_sec=0.05)
        print("READY", file=sys.stderr, flush=True)
        for line in sys.stdin:
            row = json.loads(line)
            for topic, msg in run.process(row, node.get_clock().now().nanoseconds):
                pubs[topic].publish(msg)
            rclpy.spin_once(node, timeout_sec=0)
        return run.summary()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", type=Path, help="test a saved status.ndjson.gz without ROS output")
    args = parser.parse_args()
    print(json.dumps(offline(args.dry_run) if args.dry_run else live(), indent=2))
