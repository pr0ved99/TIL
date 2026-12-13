"""Compare the host-stamped C1 scans in a stationary MCAP with EKF poses and the live readout."""
import argparse
from bisect import bisect_left
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

import yaml
import rosbag2_py
from rclpy.serialization import deserialize_message
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan

bench = Path(__file__).resolve().parents[4] / "05_ROS2_Integration" / "bench"
sys.path.insert(0, str(bench / "rplidar_c1"))
from live_esp_frame import front_readout


def time_ns(msg):
    return msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec


def check(folder, examples):
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(folder / "bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    scans, poses, yaw = [], [], []
    while reader.has_next():
        topic, raw, _ = reader.read_next()
        if topic == "/odom":
            pose = deserialize_message(raw, Odometry)
            assert pose.header.frame_id == "odom" and pose.child_frame_id == "base_footprint"
            poses.append(time_ns(pose))
            q = pose.pose.pose.orientation
            yaw.append(math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z)))
        elif topic == "/c1_live/scan":
            scans.append(deserialize_message(raw, LaserScan))
    seq = [int(n) for n in re.findall(r"Published C1 scan (\d+)", (folder / "scan.log").read_text())]
    assert len(seq) == len(scans) > 1 and len(poses) > 1
    assert all(a < b for a, b in zip(poses, poses[1:]))
    assert all(a < b for a, b in zip(seq, seq[1:]))
    assert all(time_ns(a) < time_ns(b) for a, b in zip(scans, scans[1:]))
    nearest, brackets, labels, distances = [], [], {}, []
    captured = {}
    for path in folder.glob("live_marker_*.yaml"):
        with path.open() as f:
            marker = next(yaml.safe_load_all(f))
        stamp = marker["header"]["stamp"]
        captured[stamp["sec"] * 10**9 + stamp["nanosec"]] = marker["text"]
    matches = {}
    for n, scan in zip(seq, scans):
        t = time_ns(scan)
        i = bisect_left(poses, t)
        assert 0 < i < len(poses), f"Scan {n} outside the pose interval"
        nearest.append(min(t-poses[i-1], poses[i]-t)/1e6)
        brackets.append((poses[i]-poses[i-1])/1e6)
        if n in examples:
            labels[n] = front_readout(scan, n).text
        # Compute the sector from ROS angles independently of the RViz marker implementation.
        front = [r for k,r in enumerate(scan.ranges)
                 if abs(scan.angle_min+k*scan.angle_increment) <= math.radians(5)+1e-6
                 and scan.range_min <= r <= scan.range_max]
        if front:
            distances.append(min(front))
        if t in captured:
            rendered = f"{min(front):.2f} m" if front else "no return"
            assert captured[t] == f"Front +/-5 deg: {rendered}   |   scan {n}"
            matches[n] = captured[t]
    assert len(matches) == len(captured), "Marker stamp missing from scan bag"
    assert set(labels) == set(examples), "Unknown scan number"
    net_yaw = math.remainder(yaw[-1]-yaw[0], math.tau)
    return dict(scan_stamp="PC reception, not sensor acquisition", scans=len(seq),
                span_s=round((time_ns(scans[-1])-time_ns(scans[0]))/1e9, 4),
                nearest_pose_ms=dict(median=round(median(nearest), 3), maximum=round(max(nearest), 3)),
                max_bracket_ms=round(max(brackets), 3), net_yaw_deg=round(math.degrees(net_yaw), 4),
                front_with_return=len(distances),
                front_median_m=round(median(distances), 4) if distances else None,
                front_min_m=round(min(distances), 5) if distances else None,
                front_max_m=round(max(distances), 5) if distances else None,
                live_marker_matches=matches, replay_readouts=labels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("examples", nargs="*", type=int)
    args = parser.parse_args()
    print(json.dumps(check(args.folder, args.examples), indent=2))
