"""Recompute before-goal cost changes and near returns from the two original recordings."""
from pathlib import Path
import json
import sys

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]/"05_ROS2_Integration/bench"
sys.path.insert(0, str(BENCH/"room_localization"))
from room_data import (LaserScan, Room, SEED, TFMessage, deserialize_message, mount,
                       require, rosbag2_py, stamp)

CASES = {"1931": "2027-01-02_room02_stationary", "2010": "2027-01-02_room02_live"}


def load(case, variant):
    folder = HERE/case/variant
    result, = folder.glob("*.json")
    data = json.loads(result.read_text())
    require(data["mode"] == "PC_ONLY" and data["ack"] == "synthetic" and
            data["release"].startswith("BV,RELEASE,"), "unexpected transport or end state")
    if variant == "c1":
        require(data["status"] == "ABORTED" and data["error_code"] == 208
                and not data["path_xy"] and not data["sets"], "expected planner refusal")
    else:
        require(data["status"] == "CANCELED" and len(data["sets"]) == 10
                and data["path_xy"], "expected PC preview")
    with np.load(folder/"before.npz") as src:
        maps = {k: src[k] for k in ("global", "local")}
    return data, maps


def read_scans(folder, topic, end=None):
    reader = rosbag2_py.SequentialReader()
    store = rosbag2_py.StorageOptions(uri=str(HERE.parent/folder/"bag"), storage_id="mcap")
    reader.open(store, rosbag2_py.ConverterOptions("", ""))
    reader.set_filter(rosbag2_py.StorageFilter(topics=["/tf_static", topic]))
    static, scans = {}, []
    while reader.has_next():
        key, raw, _ = reader.read_next()
        if key == "/tf_static":
            for tf in deserialize_message(raw, TFMessage).transforms:
                static[tf.child_frame_id] = tf
        else:
            msg = deserialize_message(raw, LaserScan)
            if end is None or stamp(msg) <= end:
                scans.append(msg)
    return scans, mount(static)


def right_side(folder):
    # Same body-frame region in the raw scans, including scans before initialization.
    scans, (offset, yaw) = read_scans(folder, "/c1_live/scan")
    require(np.allclose(offset, [.081378, 0]) and np.isclose(np.cos(yaw), 1.), "mount")
    counts = []
    for scan in scans:
        r = np.asarray(scan.ranges)
        angles = yaw+scan.angle_min+np.arange(len(r))*scan.angle_increment
        x, y = offset[0]+r*np.cos(angles), offset[1]+r*np.sin(angles)
        counts.append(int(np.sum(np.isfinite(r) & (r >= scan.range_min) & (r <= scan.range_max)
                                 & (.03 < x) & (x < .07) & (-.18 < y) & (y < -.134))))
    return dict(scans=len(scans), with_hits=sum(bool(c) for c in counts), hits=sum(counts))


def close_returns(case, end):
    scans, (offset, yaw) = read_scans(CASES[case], "/c1_map/scan", end)
    require(stamp(scans[-1]) == end, "unknown scan")
    hits = []
    for scan in scans[SEED:]:
        r = np.asarray(scan.ranges)
        i = np.flatnonzero(np.isfinite(r) & (r >= scan.range_min) & (r <= scan.range_max))
        a = yaw+scan.angle_min+i*scan.angle_increment
        xy = offset+r[i, None]*np.column_stack((np.cos(a), np.sin(a)))
        hits.append(xy[np.linalg.norm(xy, axis=1) < .23])
    pts = np.vstack(hits)
    return pts, dict(scans=len(hits), with_near=sum(bool(len(h)) for h in hits), count=len(pts),
                     median_xy_mm=(np.median(pts, axis=0)*1000).round(1).tolist(),
                     min_xy_mm=(pts.min(axis=0)*1000).round(1).tolist(),
                     max_xy_mm=(pts.max(axis=0)*1000).round(1).tolist())


def compare(room, base, costs, xy):
    require(base.shape == costs.shape == room.grid.shape and costs.dtype == np.uint8, "grid")
    require(np.all(costs[base == 254] == 254), "static obstacle removed")
    added = (base < 254) & (costs == 254)
    positions = room.origin+(np.argwhere(added)[:, ::-1]+.5)*room.step
    require(len(positions) > 0, "no C1 marks")
    d = np.linalg.norm(positions-xy, axis=1)
    idx = tuple(np.floor((xy-room.origin)/room.step).astype(int)[::-1])
    return dict(changed=int(np.sum(base != costs)), added=len(d),
                beyond_10cm=int(np.sum(room.tree.query(positions)[0] > .10)),
                start=int(costs[idx]), nearest_added_mm=round(float(d.min()*1000), 1),
                added_in_23cm=int(np.sum(d < .23)))


def check(case, room):
    baseline, ref = load(case, "static")
    xy = np.array(baseline["pose_xy_yaw_deg"][:2])
    start = tuple(np.floor((xy-room.origin)/room.step).astype(int)[::-1])
    end = baseline["accepted_at"]["scan_ns"]
    pts, near = close_returns(case, end)
    require((pts[:, 1] < -.134).all(), "unexpected near reflections")
    report = dict(scan_ns=end, sensor=near, static=dict(path=len(baseline["path_xy"]),
                  start={key: int(m[start]) for key, m in ref.items()}))
    for variant in (["c1", "diagnostic"] if case == "2010" else ["c1"]):
        doc, maps = load(case, variant)
        require(doc["map_sha256"] == baseline["map_sha256"] == room.digest
                and doc["goal_xy_yaw_deg"] == baseline["goal_xy_yaw_deg"]
                and np.allclose(doc["pose_xy_yaw_deg"], baseline["pose_xy_yaw_deg"], atol=1e-6)
                and doc["accepted_at"]["scan_ns"] == end, "different start conditions")
        before = doc["costmaps"]["before"]
        require(all(abs(t-baseline["costmaps"]["before"][k]) <= 10_000_000
                    for k, t in before.items()), "different observation windows")
        result = {key: compare(room, ref[key], m, xy) for key, m in maps.items()}
        for v in result.values():
            require(v["beyond_10cm"] > 0, "only map-edge disagreement")
            require((v["start"] == 253 and v["added_in_23cm"] > 0) if variant == "c1"
                    else (v["start"] < 253 and not v["added_in_23cm"]), "unexpected start cost")
        result.update(path=len(doc["path_xy"]), sets=len(doc["sets"]), status=doc["status"])
        report[variant] = result
    return report


if __name__ == "__main__":
    room = Room()
    for filename, key in (("planner.yaml", "global_costmap"), ("precise_30mm.yaml", "local_costmap")):
        cfg = yaml.safe_load((HERE/filename).read_text())[key][key]["ros__parameters"]
        require(cfg["c1_obstacles"]["c1"]["obstacle_min_range"] == 0., "changed input")
    report = {k: check(k, room) for k in CASES}
    older = ["2026-12-14_sensor_link_19/run02", "2026-12-14_sensor_link_24/run01",
             "2026-12-14_sensor_link_25/run01"]
    report["raw_right_side"] = {name: right_side(name) for name in [*older, *CASES.values()]}
    print(json.dumps(report, indent=2))
