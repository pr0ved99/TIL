"""Recheck the 20:10 stationary session offline. No ROS node, socket or command."""
from collections import defaultdict
from datetime import datetime
import gzip
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
from rosidl_runtime_py.utilities import get_message

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]/"05_ROS2_Integration/bench"
sys.path[:0] = [str(BENCH/k) for k in ("nav2_first_goal", "encoder_odom", "room_localization")]
from nav2_sensors import LIMIT_NS
from ros2_zero import check_status
from room_data import (SEED, Room, compose, deserialize_message, initialize, require,
                       rosbag2_py, sensor_bag, stamp, transform)
from wifi_samples import count

TOPICS = dict(scan="/c1_map/scan", wheel="/wheel/odom", imu="/imu/data", odom="/odom")


def header_times():
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(HERE/"bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()}
    require(set(types) == set(TOPICS.values()) | {"/tf", "/tf_static", "/c1_live/scan",
            "/c1_live/front_range", "/joint_states", "/tmr_motion/estimate"}, "recorded topics")
    data = defaultdict(list)
    while reader.has_next():
        topic, raw, _ = reader.read_next()
        if topic not in ("/tf", "/tf_static"):
            data[topic].append(stamp(deserialize_message(raw, types[topic])))
    for key, times in data.items():
        require(np.all(np.diff(times) > 0), "non-increasing "+key)
    return data


def check_events(d, stamps):
    require((d["mode"], d["clock"], d["ack"], d["cause"], d["status"]) ==
            ("PC_ONLY", "system", "synthetic", "cancel", "CANCELED"), "preview type")
    require((HERE/"preview.log").read_text().endswith("PC PREVIEW COMPLETE\n"), "incomplete")
    require(len(d["sets"]) == 10 and d["run"].startswith("BV,DV1_RUN,") and
            d["release"].startswith("BV,RELEASE,"), "frame sequence")
    for q, row in enumerate(d["sets"], 2):
        frame = row["frame"]
        require(frame.startswith("BV,DV1_SET,"), "expected SET")
        fields = dict(p.split("=") for p in frame.split(",")[2:])
        require(int(fields["q"]) == q and all(0 < int(fields[k]) <= 500 for k in "lr"),
                "unexpected target")
    events = [d["accepted_at"], *[v["observed_at"] for v in d["sets"]],
              d["released_at"], d["canceled_at"]]
    now = np.array([e["system_ns"] for e in events])
    require(np.all(np.diff(now) > 0), "event order")
    results = {}
    for key, topic in TOPICS.items():
        headers = np.array(stamps[topic])
        seen = np.array([e[key+"_ns"] for e in events])
        require(np.isin(seen, headers).all() and np.all(np.diff(seen) >= 0)
                and seen[-2] > seen[0], "unmatched or frozen "+key)
        age = now-seen
        require(age.min() >= 0 and age.max() <= LIMIT_NS[key], "sensor age "+key)
        during = headers[(headers >= seen[0]) & (headers <= seen[-1])]
        require(np.diff(during).max() <= LIMIT_NS[key], "sensor gap "+key)
        results[key] = dict(messages=len(headers), max_event_age_ms=round(age.max()/1e6, 3),
                            max_gap_ms=round(np.diff(during).max()/1e6, 3))
    return dict(events=len(events), streams=results, to_cancel_ms=round((now[-1]-now[0])/1e6, 3))


def held_points(odom, clouds, seed):
    return np.vstack([transform(c, compose(seed, p))
                      for c, p in zip(clouds[SEED:], odom[SEED:])])


def position(d, stamps):
    room = Room()
    times, odom, clouds, _, _ = sensor_bag(HERE/"bag", expected=126)
    for topic in (TOPICS["scan"], "/c1_live/scan", "/c1_live/front_range"):
        require(np.array_equal(stamps[topic], times), "lidar headers")
    seq = re.findall(r"Published C1 scan (\d+)", (HERE/"scan.log").read_text())
    require(list(map(int, seq)) == [i for i in range(1, 128) if i != 9], "scan sequence")
    end = json.loads((HERE/"mapper_end.json").read_text())
    require(end["grid"]["grid_sha256"] == room.digest == d["map_sha256"], "grid")
    require(d["canceled_at"]["system_ns"] < times[-1] < end["pc_ns"]
            and end["halt"] == "C1 data stale", "shutdown order")
    seed = initialize(room, odom[:SEED], clouds[:SEED])[0][1]
    require(np.allclose(compose(seed, odom[SEED]), [d["initial_pose"][k] for k in ("x", "y", "yaw")],
                        rtol=0, atol=1e-5), "initial pose")
    i = list(times).index(d["scan_ns"])
    x, y, a = d["pose_xy_yaw_deg"]
    pose = x, y, math.radians(a)
    require(np.array_equal(transform(clouds[i], pose).round(4), d["scan_xy"]), "display scan")
    dist = room.distances(clouds[i], pose)
    require(np.sum(dist <= .1) == d["aligned_points_10cm"] and
            math.isclose(np.median(dist), d["median_residual_m"]), "preview residual")
    target = d["goal_xy_yaw_deg"][:2]
    require(math.dist(d["path_xy"][-1], target) < .001 and
            math.isclose(math.dist([x, y], target), d["distance_m"]), "goal")
    # Freeze the initial map-to-odom transform. No later AMCL updates enter this score.
    xy = held_points(odom, clouds, seed)
    held = room.tree.query(xy)[0]
    return dict(scans=len(times), missing_sequence=[9], max_gap_ms=round(np.diff(times).max()/1e6, 3),
                display_sequence=int(seq[i]), held_out_scans=len(times)-SEED,
                within_10cm=int(np.sum(held <= .1)), points=len(held),
                outside_negative_y=int(np.sum((held > .1) & (xy[:, 1] < 0))),
                median_mm=round(np.median(held)*1000, 2))


def read(file):
    with gzip.open(HERE/file) as f:
        rows = list(map(json.loads, f))
    require(np.all(np.diff([row["monotonic_ns"] for row in rows]) > 0), "receipt order")
    for row in rows:
        s = row["status"]
        require(s["state"] == "FAULT" and s["reason"] == "ESTOP_ACTIVE"
                and s["pair41"]["state"] == "MATCH" and s["stm_connected"] and not s["stm_stale"]
                and s["encoder_valid"] and s["k1"]["valid"] and s["k1"]["j8_uv"] < 300000
                and not any(s[k] for k in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps",
                                          "err", "drop")), "unexpected board state")
        row["pos"] = count(s["left_count"]), count(s["right_count"])
    return rows


def pc_ns(row):
    return round(datetime.fromisoformat(row["pc_time"]).timestamp()*1e9)


def telemetry(scans):
    rows = read("status.ndjson.gz")
    tail = read("final_low.ndjson.gz")
    early = [read(f"early/{i:02}.ndjson.gz") for i in (1, 2, 3)]
    boots = {(r["status"]["boot_id"], r["status"]["pair41"]["stm"])
             for data in [*early, rows, tail] for r in data}
    require(len(boots) == 1, "changed boot")
    require(len(tail) >= 100 and pc_ns(tail[0]) > pc_ns(rows[-1]), "missing shutdown tail")
    for data in [*early, rows]:
        transitions = [r["pos"] for i, r in enumerate(data) if not i or r["pos"] != data[i-1]["pos"]]
        require(transitions == [(0, 0), (0, -1)] + ([(0, 0)] if data is rows else []), "S1 edge")
    require(all(r["status"]["k1"]["state"] == "BOTH_LOW" for r in rows[:100]+tail), "low rails")
    block = [r for r in rows if r["status"]["k1"]["state"] == "J7_ONLY"]
    require(rows[rows.index(block[0]):rows.index(block[-1])+1] == block, "broken J7 interval")
    require(pc_ns(block[0])+2_000_000_000 < scans[0] < scans[-1]
            and scans[-1] < pc_ns(rows[rows.index(block[-1])+1]), "scan interval")
    require(np.diff([r["monotonic_ns"] for r in block]).max() < 250_000_000, "status gap")
    for r in block:
        s = r["status"]
        require(r["pos"] == (0, -1) and s["left_cps"] == s["right_cps"] == 0
                and 10800000 <= s["k1"]["j7_uv"] <= 12800000, "movement or supply")
        # Evaluate the existing physical precondition on raw data. Never call a sender.
        try:
            check_status(s, next(iter(boots)))
        except ValueError as exc:
            require(str(exc) == "voltage changed", "different gate")
        else:
            raise ValueError("real start check allowed")
    require(all(r["status"]["left_cps"] == r["status"]["right_cps"] == 0 for r in tail),
            "motion after shutdown")
    return dict(total=len(rows), j7_only=len(block), real_gate_denials=len(block),
                final_low=len(tail), peak_j8_uv=max(r["status"]["k1"]["j8_uv"] for r in rows))


if __name__ == "__main__":
    preview = json.loads((HERE/"preview.json").read_text())
    headers = header_times()
    report = dict(timing=check_events(preview, headers), alignment=position(preview, headers),
                  telemetry=telemetry(headers[TOPICS["scan"]]))
    print(json.dumps(report, indent=2, allow_nan=False))
