"""Feed the same recorded ROS inputs to three offline EKFs at original arrival spacing."""
from collections import defaultdict
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time

from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu
import rclpy
from rclpy.serialization import deserialize_message
import rosbag2_py
import xacro
import yaml

from run_stationary import executable, stop, ROS, HERE

INPUTS = {"/wheel/odom": Odometry, "/imu/data": Imu}
CASES = {"base": {}, "predict": {"predict_to_current_time": True},
         "history": {"predict_to_current_time": True, "smooth_lagged_data": True,
                     "history_length": 0.5}}


def inputs():
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(HERE / "run01/bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    while reader.has_next():
        topic, raw, ns = reader.read_next()
        if topic in INPUTS:
            yield topic, deserialize_message(raw, INPUTS[topic]), ns


def run(node, tmp, stack):
    def start(pkg, exe, name, params, remap):
        config = tmp / (name + ".yaml")
        config.write_text(json.dumps({name: {"ros__parameters": params}}))
        p = subprocess.Popen([executable(pkg, exe), "--ros-args", "-r", "__node:=" + name,
                              "--params-file", str(config), *remap])
        stack.callback(stop, p)

    model = xacro.process_file(str(ROS / "src/tmr_description/urdf/tmr.urdf.xacro"),
                               mappings={"physical_c1": "true"}).toxml()
    start("robot_state_publisher", "robot_state_publisher", "rsp", {"robot_description": model}, [])
    base = yaml.safe_load((ROS / "src/tmr_sim/config/ekf.yaml").read_text())["ekf_filter_node"]["ros__parameters"]
    base.update(use_sim_time=False, odom0="/wheel/odom", publish_tf=False)
    pubs = {k: node.create_publisher(t, k, 20) for k, t in INPUTS.items()}
    results = defaultdict(list)
    for key, params in CASES.items():
        node.create_subscription(Odometry, "/" + key, results[key].append, 2000)
        start("robot_localization", "ekf_node", "ekf_" + key, {**base, **params},
              ["-r", "odometry/filtered:=/" + key])

    deadline = time.monotonic() + 12
    while any(p.get_subscription_count() != len(CASES) for p in pubs.values()):
        if time.monotonic() >= deadline:
            raise RuntimeError("Check input subscribers and domain isolation")
        rclpy.spin_once(node, timeout_sec=.02)
    rows = list(inputs())
    assert len(rows) == 701
    origin = time.monotonic_ns() + 1_000_000_000
    shift = time.time_ns() + 1_000_000_000 - rows[0][2]
    worst = 0
    for t, m, ns in rows:
        stamp = m.header.stamp
        stamp.sec, stamp.nanosec = divmod(stamp.sec * 10**9 + stamp.nanosec + shift, 10**9)
        target = origin + ns - rows[0][2]
        while (left := target - time.monotonic_ns()) > 0:
            rclpy.spin_once(node, timeout_sec=left / 1e9)
        worst = max(worst, time.monotonic_ns() - target)
        pubs[t].publish(m)
    until = time.monotonic() + .25
    while time.monotonic() < until:
        rclpy.spin_once(node, timeout_sec=.01)
    summary = {"worst_replay_schedule_lag_ms": round(worst / 1e6, 3)}
    for label, values in results.items():
        times = [m.header.stamp.sec * 10**9 + m.header.stamp.nanosec for m in values]
        assert len(times) > 2
        gaps = [b-a for a, b in zip(times, times[1:])]
        assert min(gaps) > 0
        yaw_rates = [abs(m.twist.twist.angular.z) for m in values]
        assert all(math.isfinite(x) for x in yaw_rates) and max(yaw_rates) > 0
        summary[label] = dict(options=CASES[label], count=len(times),
                              hz=round(1e9*len(gaps)/(times[-1]-times[0]), 3),
                              max_gap_ms=round(max(gaps)/1e6, 3),
                              max_abs_wz_rad_s=max(yaw_rates),
                              max_xy_m=max(math.hypot(m.pose.pose.position.x,
                                                      m.pose.pose.position.y) for m in values))
    return summary


if __name__ == "__main__":
    if os.getenv("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST" or not int(os.getenv("ROS_DOMAIN_ID", 0)):
        raise SystemExit("Use an isolated local ROS domain")
    rclpy.init()
    node = rclpy.create_node("tmr_compare_ekf")
    try:
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            print(json.dumps(run(node, Path(tmp), stack), indent=2))
    finally:
        node.destroy_node()
        rclpy.shutdown()
