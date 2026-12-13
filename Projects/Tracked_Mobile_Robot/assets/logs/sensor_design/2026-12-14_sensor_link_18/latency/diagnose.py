"""Correlate callback entry, ROS source and reception time in the two ground captures."""
from collections import defaultdict
from datetime import datetime, timezone, timedelta
import gzip
import json
from pathlib import Path
import sys
import re

import numpy as np
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

from probe_mcap import messages

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4]/"05_ROS2_Integration/bench/encoder_odom"))
from wifi_motion import Motion, pc_time_ns

TYPES = {"/wheel/odom": "nav_msgs/msg/Odometry", "/imu/data": "sensor_msgs/msg/Imu",
         "/joint_states": "sensor_msgs/msg/JointState"}
KST = timezone(timedelta(hours=9))


def wall_ns(row):
    dt = datetime.fromisoformat(row["pc_time"])
    return int(dt.timestamp())*10**9 + dt.microsecond*1000


def local(ns):
    return datetime.fromtimestamp(ns//10**9, KST).strftime("%H:%M:%S.") + f"{ns%10**9:09d}"


def ms(ns):
    return round(ns / 1e6, 6)


def describe(data):
    return dict(n=len(data), median_ms=round(float(np.median(data)), 6),
                p99_ms=round(float(np.percentile(data,99)), 6), max_ms=round(float(max(data)), 6))


def inspect(name):
    run = HERE.parent/name
    with gzip.open(run/"status.ndjson.gz") as f:
        rows = list(map(json.loads, f))
    pc = np.array([wall_ns(r) for r in rows])
    delta = np.diff([r["elapsed_ms"] for r in rows])
    uptime = np.diff([r["status"]["uptime_ms"] for r in rows])
    assert np.max(np.abs(np.diff(pc)/1e6-delta)) < 1
    k = int(np.argmax(delta))
    start, end = int(pc[k]), int(pc[k+1])
    by_topic = defaultdict(list)
    for topic, logged, sent, msg in messages(run/"bag/bag_0.mcap"):
        by_topic[topic].append((sent, logged, msg))
    # Recompute PC messages from the ordered raw input. Compare the recorded
    # prefix only. The latest receiver accepts two additional rows in run03.
    types = {k:get_message(v) for k,v in TYPES.items()}
    matched = defaultdict(int)
    by_row = defaultdict(dict)
    motion = Motion()
    for i,row in enumerate(rows):
        if all(matched[t] == len(by_topic[t]) for t in TYPES):
            break
        for topic, expected in motion.process(row, pc_time_ns(row)):
            sent, logged, raw = by_topic[topic][matched[topic]]
            assert expected == deserialize_message(bytes(raw),types[topic])
            by_row[i][topic] = (sent,logged)
            matched[topic] += 1
    assert all(matched[t] == len(by_topic[t]) for t in TYPES)
    topics = ("/wheel/odom","/joint_states","/imu/data","/tmr_motion/estimate","/odom","/c1_live/scan")
    latency = {t:describe([ms(r-s) for s,r,_ in by_topic[t]]) for t in topics}
    overlap = {t:[ms(s-start) for s,r,_ in by_topic[t] if start<=s<end] for t in topics}
    scans = by_topic["/c1_live/scan"]
    labels = [int(v) for v in re.findall(r"Published C1 scan (\d+)",(run/"scan.log").read_text())]
    assert len(labels)==len(scans)
    skipped = []
    for j in np.flatnonzero(np.diff(labels)>1):
        lo, hi = scans[j][0], scans[j+1][0]
        mask = (pc[1:]>lo)&(pc[:-1]<hi)
        skipped.append(dict(first_missing=labels[j]+1,count=labels[j+1]-labels[j]-1,
                            scan_gap_ms=ms(hi-lo), callback_count=int(sum((pc>=lo)&(pc<hi))),
                            max_intersecting_callback_gap_ms=round(float(max(delta[mask])),3)))
    prev = by_row[k]
    before = {topic:dict(source=local(s), receive=local(r), elapsed_ms=ms(r-s),
                         callback_to_source_ms=ms(s-start)) for topic,(s,r) in prev.items()}
    return dict(verified_input_counts=matched, status_intervals=describe(delta),
                esp_uptime_intervals=describe(uptime), source_to_receive=latency,
                max_gap=dict(start_kst=local(start),end_kst=local(end),row=k+1,
                             tel=rows[k]["status"]["tel_count"],esp_step_ms=int(uptime[k]),
                             duration_ms=round(float(delta[k]),6),
                             first_row_publications=before,
                             source_ms_since_start=overlap,
                             scan_numbers=[i for i,(s,_,_) in zip(labels,scans) if start<=s<end]),
                scan_discontinuities=skipped)


if __name__=="__main__":
    print(json.dumps({name:inspect(name) for name in ("run03","run04")},indent=2))
