"""Check the receive-only ROOM-02 recording on a PC without starting a ROS node."""
from collections import defaultdict
from pathlib import Path
import gzip
import json
import math
import sys

import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[3]/"05_ROS2_Integration/bench/encoder_odom"))
from wifi_motion import offline

with gzip.open(ROOT/"status.ndjson.gz") as stream:
    states = [json.loads(line)["status"] for line in stream]
if not __debug__:
    sys.exit("Run without -O")
assert len(states) == 517
assert all(s["pair41"]["state"] == "MATCH" and s["reason"] == "ESTOP_ACTIVE"
           and s["k1"]["valid"] and s["k1"]["state"] == "BOTH_LOW" and s["err"] == 1
           and not any(s[k] for k in ("drop", "left_pwm", "right_pwm", "left_cps", "right_cps"))
           for s in states)
assert len({(s["boot_id"], s["pair41"]["stm"], s["left_count"], s["right_count"]) for s in states}) == 1
report = dict(status=len(states), motion=offline(ROOT/"status.ndjson.gz"), topics={})
reader = rosbag2_py.SequentialReader()
reader.open(rosbag2_py.StorageOptions(uri=str(ROOT/"bag"), storage_id="mcap"),
            rosbag2_py.ConverterOptions("", ""))
types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()}
msgs = defaultdict(list)
while reader.has_next():
    name, raw, _ = reader.read_next()
    msg = deserialize_message(raw, types[name])
    if name == "/tf":
        msgs["pose_tf"].extend(t for t in msg.transforms if
                               (t.header.frame_id, t.child_frame_id) == ("odom", "base_footprint"))
    elif name != "/tf_static":
        msgs[name].append(msg)
odom = msgs["/odom"]
assert odom and odom == msgs["/tmr_motion/estimate"]
assert len(odom) == len(msgs["pose_tf"])
for sample, tf in zip(odom, msgs["pose_tf"]):
    pos, tr = sample.pose.pose.position, tf.transform.translation
    assert sample.header == tf.header and sample.child_frame_id == tf.child_frame_id
    assert (pos.x, pos.y, pos.z) == (tr.x, tr.y, tr.z)
    assert sample.pose.pose.orientation == tf.transform.rotation
for name in ("/wheel/odom", "/imu/data", "/tmr_motion/estimate", "/odom"):
    stamps = [msg.header.stamp for msg in msgs[name]]
    delta = np.diff([t.sec * 10**9 + t.nanosec for t in stamps]) / 1e6
    assert delta.min() > 0 and delta.max() <= 250
    report["topics"][name] = dict(count=len(stamps), hz=round(1000/delta.mean(), 3),
                                  max_stamp_gap_ms=round(delta.max(), 3))
assert all(m.twist.twist.linear.x == 0 for m in msgs["/wheel/odom"])
positions = [s.pose.pose.position for s in odom]
yaw = np.unwrap([2*math.atan2(m.pose.pose.orientation.z, m.pose.pose.orientation.w) for m in odom])
span = odom[-1].header.stamp.sec - odom[0].header.stamp.sec
span += (odom[-1].header.stamp.nanosec - odom[0].header.stamp.nanosec)/1e9
report.update(odom_seconds=round(span, 3), tf_matched=len(odom), yaw_change_deg=round(math.degrees(yaw[-1]-yaw[0]), 5),
              max_displacement_m=max(math.hypot(p.x-positions[0].x,p.y-positions[0].y) for p in positions),
              gyro_mean_rad_s=round(np.mean([m.angular_velocity.z for m in msgs["/imu/data"]]), 7))
print(json.dumps(report, indent=2, allow_nan=False))
