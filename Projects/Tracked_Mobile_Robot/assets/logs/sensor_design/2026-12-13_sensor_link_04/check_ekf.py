"""Replay the fixed, stationary SENSOR-LINK-04 fixture in an isolated ROS domain."""
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time

from ament_index_python.packages import get_package_prefix
from nav_msgs.msg import Odometry
import rclpy
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import Imu, JointState
from tf2_msgs.msg import TFMessage
from rosbag2_interfaces.srv import Resume
import rosbag2_py
import xacro

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[3] / "05_ROS2_Integration/src"
TYPES = {"/wheel/odom": Odometry, "/joint_states": JointState, "/imu/data": Imu}


def stamp_ms(msg):
    t = msg.header.stamp
    return t.sec * 1000 + t.nanosec / 1e6


def reference():
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(HERE / "input"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    expected = defaultdict(list)
    while reader.has_next():
        topic, data, ns = reader.read_next()
        msg = deserialize_message(data, TYPES[topic])
        assert stamp_ms(msg) == ns / 1e6
        expected[topic].append(msg)
    assert all(len(expected[k]) == 346 for k in TYPES)
    return expected


def executable(pkg, name):
    return str(Path(get_package_prefix(pkg)) / "lib" / pkg / name)


def play(node, tmp):
    actual = defaultdict(list)
    for topic, cls in {**TYPES, "/odom": Odometry}.items():
        node.create_subscription(cls, topic, actual[topic].append, 1500)

    def collect(msg):
        for t in msg.transforms:
            if (t.header.frame_id, t.child_frame_id) == ("odom", "base_footprint"):
                actual["tf"].append(t)

    node.create_subscription(TFMessage, "/tf", collect, 1500)
    urdf = tmp / "model.yaml"
    description = xacro.process_file(str(SRC / "tmr_description/urdf/tmr.urdf.xacro"),
                                       mappings={"physical_c1": "true"}).toxml()
    urdf.write_text(json.dumps({"robot_state_publisher": {"ros__parameters": {
        "robot_description": description, "use_sim_time": True}}}))
    jobs = []
    try:
        jobs.append(subprocess.Popen([executable("robot_state_publisher", "robot_state_publisher"),
                                      "--ros-args", "--params-file", str(urdf)]))
        jobs.append(subprocess.Popen([executable("robot_localization", "ekf_node"), "--ros-args",
                                      "-r", "__node:=ekf_filter_node", "--params-file",
                                      str(SRC / "tmr_sim/config/ekf.yaml"),
                                      "-p", "odom0:=/wheel/odom", "-p", "publish_tf:=true",
                                      "-r", "odometry/filtered:=/odom"]))
        jobs.append(subprocess.Popen(["ros2", "bag", "play", str(HERE / "input"),
                                      "--clock", "100", "--start-paused", "--wait-for-all-acked", "2000",
                                      "--disable-keyboard-controls"], stdout=subprocess.DEVNULL))
        resume = node.create_client(Resume, "/rosbag2_player/resume")
        if not resume.wait_for_service(timeout_sec=10):
            raise RuntimeError("Replay service missing")
        deadline = time.monotonic() + 10
        while any(node.count_publishers(t) != 1 or node.count_subscribers(t) < 2 for t in TYPES):
            if time.monotonic() > deadline:
                raise RuntimeError("ROS connections not established")
            rclpy.spin_once(node, timeout_sec=0.05)
        time.sleep(0.5)
        req = resume.call_async(Resume.Request())
        rclpy.spin_until_future_complete(node, req, timeout_sec=3)
        if not req.done() or req.exception():
            raise RuntimeError("Cannot resume")
        deadline = time.monotonic() + 55
        while jobs[-1].poll() is None:
            if time.monotonic() > deadline or any(p.poll() is not None for p in jobs[:-1]):
                raise RuntimeError("Timeout or early ROS node exit")
            rclpy.spin_once(node, timeout_sec=0.05)
        if jobs[-1].returncode:
            raise RuntimeError("Playback failed")
        deadline = time.monotonic() + 0.5
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.02)
    finally:
        for job in reversed(jobs):
            if job.poll() is None:
                job.terminate()
                try:
                    job.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    job.kill()
                    job.wait()
    return actual


def check(actual, expected):
    for topic in TYPES:
        missing = set(map(stamp_ms, expected[topic])) - set(map(stamp_ms, actual[topic]))
        assert actual[topic] == expected[topic], (topic, len(actual[topic]), sorted(missing)[:10])
    odom = actual["/odom"]
    assert odom and all(m.header.frame_id == "odom" and m.child_frame_id == "base_footprint"
                        for m in odom)
    stamps = list(map(stamp_ms, odom))
    assert stamps == list(map(stamp_ms, actual["tf"]))
    assert all(a < b for a, b in zip(stamps, stamps[1:])) and stamps[-1] - stamps[0] > 34000
    assert all(math.isfinite(m.twist.twist.angular.z) for m in odom)
    assert any(abs(m.twist.twist.angular.z) > 1e-6 for m in odom)
    dist = max(math.hypot(m.pose.pose.position.x, m.pose.pose.position.y) for m in odom)
    assert dist < 1e-6
    imu = list(map(stamp_ms, actual["/imu/data"]))
    assert [x for x in imu if 177730 <= x <= 178330] == [177730, 178330]
    return {"fixture": "stationary SENSOR-LINK-03", "inputs_equal_to_bag": True,
            "counts": {k: len(v) for k, v in actual.items()},
            "tf_matches_odom_stamps": True, "odom_span_ms": round(stamps[-1] - stamps[0], 3),
            "odom_during_gyro_gap": sum(177730 < t < 178330 for t in stamps),
            "max_abs_gyro_z_out_rad_s": max(abs(m.twist.twist.angular.z) for m in odom),
            "max_xy_m": dist}


if __name__ == "__main__":
    if os.getenv("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST" or not int(os.getenv("ROS_DOMAIN_ID", 0)):
        raise SystemExit("Set a separate ROS_DOMAIN_ID and ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST")
    expected = reference()
    rclpy.init()
    node = rclpy.create_node("sensor_link_replay_check")
    try:
        time.sleep(1)
        if any(node.count_publishers(topic) for topic in [*TYPES, "/odom", "/tf", "/clock"]):
            raise RuntimeError("Use an empty ROS domain")
        with TemporaryDirectory() as tmp:
            result = check(play(node, Path(tmp)), expected)
        print(json.dumps(result, indent=2))
    finally:
        node.destroy_node()
        rclpy.shutdown()
