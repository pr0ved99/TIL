"""Read archived status and MCAP directly. No ROS graph, GUI or robot connections."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys

import numpy as np
import rosbag2_py
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu, LaserScan
from tf2_msgs.msg import TFMessage
from rclpy.serialization import deserialize_message

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
def folder(n):
    return ROOT / f"2026-12-14_sensor_link_{n}"

for root in (folder(18), folder(31), ROOT/"2026-12-14_room_02_slip"):
    sys.path.insert(0, str(root))
from analyze import mount, stamp, WheelOdometry
from bridge import mapped, SPACING_MM, track_targets
from scan_delta import points, fit, rot
from wifi_motion import Motion, pc_time_ns

RUNS = {"18A": folder(18)/"run03", "18W": folder(18)/"run08",
        "19": folder(19)/"run02", "25": folder(25)/"run01",
        "ROOM-02": ROOT/"2026-12-14_room_02/run02"}
TYPES = {"/c1_live/scan": LaserScan, "/wheel/odom": Odometry,
         "/tf_static": TFMessage, "/imu/data": Imu}
KEYS = ("vx_mmps", "w_mradps", "left_pwm", "right_pwm", "left_count", "right_count",
        "left_cps", "right_cps", "encoder_t_ms", "stm_t_ms")
MODEL = WheelOdometry()
MM = float(MODEL.mm_per_count)
assert abs(MODEL.spacing*1000 - SPACING_MM) < 1e-6

def signature(topic, msg):
    ns = msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec
    if topic == "/wheel/odom":
        return ns, msg.twist.twist.linear.x, msg.twist.twist.angular.z
    assert msg.linear_acceleration_covariance[0] == -1 and msg.header.frame_id == 'imu_link'
    return ns, msg.angular_velocity.z

def read(name):
    path = RUNS[name]
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(path/"bag"), storage_id='mcap'),
                rosbag2_py.ConverterOptions("", ""))
    reader.set_filter(rosbag2_py.StorageFilter(topics=list(TYPES)))
    bag = {"/wheel/odom": [], "/imu/data": []}
    static, scans = {}, []
    while reader.has_next():
        topic, raw, _ = reader.read_next()
        msg = deserialize_message(raw, TYPES[topic])
        if topic == "/tf_static":
            static.update({tf.child_frame_id: tf for tf in msg.transforms})
        elif topic == "/c1_live/scan":
            assert msg.header.frame_id == 'c1_live_laser'
            scans.append(msg)
        else:
            bag[topic].append(signature(topic, msg))
    # Match board counts to the published ROS header, not the Wi-Fi arrival time.
    rx = Motion()
    rows, seen, matched = [], {}, Counter()
    cutoff = None
    with gzip.open(path/"status.ndjson.gz", "rt") as src:
        for row in map(json.loads, src):
            if "status" not in row:
                continue
            s = row["status"]
            entry = tuple(int(s[k]) for k in KEYS)
            assert seen.setdefault(entry[-1], entry) == entry
            try:
                msgs = rx.process(row, pc_time_ns(row))
            except ValueError as err:
                cutoff = str(err)
                break
            for topic, msg in msgs:
                if topic not in bag:
                    continue
                sig = signature(topic, msg)
                i = matched[topic]
                if i >= len(bag[topic]):
                    continue
                assert sig == bag[topic][i], (name, topic, i, sig, bag[topic][i])
                matched[topic] += 1
                if topic == "/wheel/odom":
                    rows.append([sig[0]*1e-9, *entry])
    assert all(matched[k] == len(v) for k,v in bag.items()), (name,matched,cutoff)
    gyro = np.asarray(bag['/imu/data'])
    gyro[:,0] *= 1e-9
    enc = np.asarray(rows)
    times = np.array([stamp(s) for s in scans])
    for t in (times, enc[:,0], gyro[:,0]):
        assert np.all(np.diff(t) > 0)
    laser = mount(static)
    meta = dict(odom=len(rows), gyro=len(gyro), scans=len(scans), replay_stop=cutoff,
                mount_mm=list(laser[0]*1000), mount_yaw=laser[1], missing_acceleration=len(gyro))
    return enc, gyro, times, [points(s, laser) for s in scans], meta

if __name__ == '__main__':
    for name in RUNS:
        enc, gyro, times, clouds, meta = read(name)
        print(name, meta, Counter(map(tuple,enc[:,1:5].astype(int))))
