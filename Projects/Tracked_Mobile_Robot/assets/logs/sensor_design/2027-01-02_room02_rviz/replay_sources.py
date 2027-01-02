"""Replay only the 21:55 sensor topics on an isolated PC. No board I/O."""
from pathlib import Path
import os
import sys
import time

import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.serialization import deserialize_message
import rosbag2_py
from rosidl_runtime_py.utilities import get_message
from std_msgs.msg import String
import xacro

HERE = Path(__file__).resolve().parent
ROS = HERE.parents[3] / "05_ROS2_Integration"
sys.path[:0] = [str(ROS / "bench" / k) for k in ("encoder_odom", "room_localization")]
from local_dds import UDP, check_local
from room_data import require, sensor_only

TOPICS = {"/tf", "/tf_static", "/odom", "/wheel/odom", "/imu/data", "/c1_map/scan"}


def records():
    bag = HERE.parent / "2027-01-02_room02_cable" / "bag"
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(bag), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()
             if t.name in TOPICS}
    require(set(types) == TOPICS, "missing sensor topic")
    reader.set_filter(rosbag2_py.StorageFilter(topics=sorted(TOPICS)))
    rows = []
    while reader.has_next():
        key, raw, recorded = reader.read_next()
        msg = deserialize_message(raw, types[key])
        if key == "/tf":
            allowed = {("odom", "base_footprint"), ("base_link", "left_wheel_link"),
                       ("base_link", "right_wheel_link")}
            require(all((tr.header.frame_id, tr.child_frame_id) in allowed
                        for tr in msg.transforms), "unexpected replay transform")
        elif key == "/tf_static":
            require(sensor_only(key, msg), "missing sensor transform")
        rows.append((key, msg, recorded))
    return types, rows


def replay(node):
    types, rows = records()
    latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    pubs = {key: node.create_publisher(cls, key, latched if key == "/tf_static" else 64)
            for key, cls in types.items()}
    model = ROS / "src/tmr_description/urdf/tmr.urdf.xacro"
    xml = xacro.process_file(str(model), mappings={"physical_c1": "true"}).toxml()
    desc = node.create_publisher(String, "/robot_description", latched)
    desc.publish(String(data=xml))
    start = next(t for k, _, t in rows if k == "/c1_map/scan") - 2_000_000_000
    offset = time.time_ns() + 1_000_000_000 - start
    print("MCAP replay · stamp offset (ns)", offset, flush=True)
    for key, msg, t in rows:
        if key == "/tf_static":
            pubs[key].publish(msg)
            continue
        if t < start:
            continue
        for item in msg.transforms if key == "/tf" else [msg]:
            ts = item.header.stamp
            ts.sec, ts.nanosec = divmod(ts.sec * 10**9 + ts.nanosec + offset, 10**9)
        time.sleep(max(0, (t + offset - time.time_ns()) / 1e9))
        pubs[key].publish(msg)


if __name__ == "__main__":
    check_local(os.environ)
    require(all(os.getenv(k) == v for k, v in UDP.items()), "use local_dds.py")
    rclpy.init(args=[])
    node = rclpy.create_node("tmr_room02_replay")
    try:
        replay(node)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
