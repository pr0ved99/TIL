"""Compare every stationary ROS input with the corresponding Wi-Fi decision."""
from collections import defaultdict
from datetime import datetime
from bisect import bisect_left
import gzip
import json
import math
from pathlib import Path
import re
import sys

import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

from run_stationary import ROS
sys.path.insert(0, str(ROS / "bench/encoder_odom"))
from wifi_stationary import Stationary


def stamp(m):
    return m.header.stamp.sec * 10**9 + m.header.stamp.nanosec


def cadence(values):
    gaps = [b-a for a, b in zip(values, values[1:])]
    assert min(gaps) > 0
    return dict(n=len(values), hz=round(1e9*len(gaps)/sum(gaps), 3),
                max_ms=round(max(gaps)/1e6, 3))


def verify(folder):
    run = Stationary()
    wanted, actual = defaultdict(list), defaultdict(list)
    with gzip.open(folder / "status.ndjson.gz", "rt") as f:
        rows = [json.loads(line) for line in f]
    for row in rows:
        now = round(datetime.fromisoformat(row["pc_time"]).timestamp() * 1e9)
        for topic, msg in run.process(row, now):
            wanted[topic].append(msg)
    report = json.loads((folder / "bridge.json").read_text())
    assert report["decisions"] == run.counts
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(folder / "bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()}
    arrival = defaultdict(list)
    static = {}
    while reader.has_next():
        topic, b, ns = reader.read_next()
        msg = deserialize_message(b, types[topic])
        if topic == "/tf":
            for t in msg.transforms:
                if (t.header.frame_id, t.child_frame_id) == ("odom", "base_footprint"):
                    actual[topic].append(t)
        elif topic == "/tf_static":
            static.update({t.child_frame_id: t.header.frame_id for t in msg.transforms})
        else:
            actual[topic].append(msg)
            arrival[topic].append(ns)
    for topic, expected in wanted.items():
        assert expected == actual[topic], (topic, len(expected), len(actual[topic]))
    odom = actual["/odom"]
    assert len(odom) == len(actual["/tf"]) > 1
    for m, t in zip(odom, actual["/tf"]):
        assert m.header == t.header and m.child_frame_id == t.child_frame_id
        assert m.pose.pose.orientation == t.transform.rotation
        assert m.pose.pose.position.x == t.transform.translation.x
        assert m.pose.pose.position.y == t.transform.translation.y
    assert all(math.isfinite(m.twist.twist.angular.z) for m in odom)
    assert max(abs(m.twist.twist.angular.z) for m in odom) > 0
    detail = dict(status_rows=len(rows), elapsed_ms=round(rows[-1]["elapsed_ms"], 3),
                max_ws_gap_ms=round(max(b["elapsed_ms"] - a["elapsed_ms"]
                                        for a, b in zip(rows, rows[1:])), 3),
                header={t: cadence(list(map(stamp, v))) for t, v in actual.items()},
                recorded={t: cadence(v) for t, v in arrival.items()},
                inputs_match=True, odom_tf_match=True,
                max_xy_m=max(math.hypot(m.pose.pose.position.x, m.pose.pose.position.y) for m in odom),
                rate_errors=(folder / "nodes.log").read_text().count("Failed to meet update rate"))


    if (folder / "scan.log").exists():
        scans = actual["/c1_live/scan"]
        assert scans and all(len(m.ranges) == 720 and m.header.frame_id == "c1_live_laser"
                             and any(math.isfinite(x) and m.range_min <= x <= m.range_max
                                     for x in m.ranges) for m in scans)
        frame = "c1_live_laser"
        chain = [frame]
        while frame != "base_footprint":
            frame = static[frame]
            assert frame not in chain
            chain.append(frame)
        seq = list(map(int, re.findall(r"Published C1 scan (\d+)", (folder / "scan.log").read_text())))
        assert all(a < b for a, b in zip(seq, seq[1:]))
        times = list(map(stamp, odom))
        gaps = []
        for m in scans:
            i = bisect_left(times, stamp(m))
            if 0 < i < len(times):
                gaps.append((times[i] - times[i-1])/1e6)
        detail["c1"] = dict(scan_log_count=len(seq), first=seq[0], last=seq[-1],
                            missing=seq[-1]-seq[0]+1-len(seq), static_frames=chain,
                            scans_between_odom=len(gaps), max_bracket_ms=max(gaps))
    return detail


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), indent=2))
