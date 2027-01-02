"""Check the USB cable comparison offline, using the original C1 region and grid math."""
from datetime import datetime
import gzip
import json
from pathlib import Path
import re
import sys

import numpy as np
import yaml

BASE = Path(__file__).resolve().parent
PREVIOUS = BASE.parent / "2027-01-02_room02_obstacles"
sys.path.insert(0, str(PREVIOUS))
from check import CASES, SEED, Room, compare, load, read_scans, require, right_side, stamp
from room_data import sensor_bag


def read(path):
    return json.loads(path.read_text())


def state_check(times):
    def capture(name):
        with gzip.open(BASE / name) as stream:
            return list(map(json.loads, stream))

    main = capture("status.ndjson.gz")
    final = capture("final_low.ndjson.gz")
    rows = main + final
    require(len(main) > 100 and len(final) >= 100, "incomplete capture")
    require(np.all(np.diff([r["monotonic_ns"] for r in rows]) > 0), "receipt order")
    states = [r["status"] for r in rows]
    require(len({(s["boot_id"], s["pair41"]["stm"]) for s in states}) == 1, "reboot")
    for s in states:
        k = s["k1"]
        require(s["pair41"]["state"] == "MATCH" and s["reason"] == "ESTOP_ACTIVE"
                and s["state"] == "FAULT" and s["stm_connected"] and not s["stm_stale"]
                and k["valid"] and k["j8_uv"] < 300000 and k["age_ms"] < 300
                and s["encoder_valid"] and s["err"] == 1 and not s["drop"]
                and not any(s[key] for key in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps")),
                "board conditions")
    require(all(r["status"]["k1"]["state"] == "BOTH_LOW" for r in main[:100] + final),
            "low rails before and after")
    high = [i for i, s in enumerate(states) if s["k1"]["state"] == "J7_ONLY"]
    require(high == list(range(high[0], high[-1]+1)), "interrupted power")
    block = [states[i] for i in high]
    require(all((int(s["left_count"]), int(s["right_count"]), s["left_cps"], s["right_cps"])
                == (0, -1, 0, 0) for s in block), "encoder movement during J7_ONLY")
    received = [round(datetime.fromisoformat(r["pc_time"]).timestamp()*1e9) for r in main]
    require(received[high[0]]+2e9 < times[0] < times[-1] < received[high[-1]+1], "scan window")
    require(max(np.diff(received)) < 250_000_000, "status gap")
    return dict(rows=len(main), j7_only=len(high), final_low=len(final),
                max_j8_uv=max(s["k1"]["j8_uv"] for s in states),
                j7_only_uv=[fn(s["k1"]["j7_uv"] for s in block) for fn in (min, max)])


def analyze():
    for filename, layer in (("planner.yaml", "global_costmap"), ("precise_30mm.yaml", "local_costmap")):
        path = BASE/"c1"/filename
        require(path.read_bytes() == (PREVIOUS/filename).read_bytes(), "costmap config changed")
        config = yaml.safe_load(path.read_text())[layer][layer]["ros__parameters"]
        require(config["c1_obstacles"]["c1"]["obstacle_min_range"] == 0., "range cutoff")
    room = Room()
    times, *_ = sensor_bag(BASE/"bag", expected=153, include_odom=True)
    raw, _ = read_scans(BASE.name, "/c1_live/scan")
    require(np.array_equal(times, [stamp(s) for s in raw]), "raw and mapped scans")
    ids = re.findall(r"Published C1 scan (\d+)", (BASE/"scan.log").read_text())
    require(list(map(int, ids)) == list(range(1, len(times)+1)), "C1 sequence")
    done, end = [read(BASE/p) for p in ("measurement.json", "mapper_end.json")]
    require(done["halt"] is None and done["forwarded"] == 99 and
            end["forwarded"] == len(times) and end["halt"] == "C1 data stale" and
            done["pc_ns"] < times[-1] < end["pc_ns"], "measurement and shutdown")
    report = dict(telemetry=state_check(times), raw={k: right_side(v) for k, v in CASES.items()})
    report["raw"]["2155"] = right_side(BASE.name)
    require(report["raw"]["2155"]["hits"] == 0, "right-side return")
    static, c1 = [read(BASE/k/"preview.json") for k in ("static", "c1")]
    old = load("2010", "c1")[0]
    xy = np.array(c1["pose_xy_yaw_deg"][:2])

    def cell(p):
        return np.floor((np.array(p[:2])-room.origin)/room.step).astype(int)

    for d in [old, load("1931", "c1")[0], static, c1]:
        require(d["map_sha256"] == room.digest and d["goal_xy_yaw_deg"] == old["goal_xy_yaw_deg"]
                and np.array_equal(cell(d["pose_xy_yaw_deg"]), cell(xy)), "map, goal or start cell")
    report["start_cell_xy"] = cell(xy).tolist()
    report["pose_shift_from_2010_mm"] = round(float(np.linalg.norm(xy-old["pose_xy_yaw_deg"][:2]))*1000, 1)
    accepted = c1["accepted_at"]["scan_ns"]
    require(accepted in times and static["accepted_at"]["scan_ns"] == accepted
            and static["pose_xy_yaw_deg"] == c1["pose_xy_yaw_deg"], "unmatched A/B replay")
    # Use every valid masked range. The localization helper uses a separate range filter.
    scans, (offset, yaw) = read_scans(BASE.name, "/c1_map/scan")
    require(np.array_equal(times, [stamp(s) for s in scans]), "scan order")
    near = []
    for scan in scans:
        r = np.asarray(scan.ranges)
        i = np.flatnonzero(np.isfinite(r) & (r >= scan.range_min) & (r <= scan.range_max))
        angles = yaw + scan.angle_min + i*scan.angle_increment
        points = offset + r[i, None]*np.column_stack((np.cos(angles), np.sin(angles)))
        near.append(points[np.linalg.norm(points, axis=1) < .23])
    first = next(i for i, pts in enumerate(near) if len(pts))
    require(times[first] > done["pc_ns"] and all((c[:, 0] > 0).all() for c in near),
            "unmatched late front returns")
    report["masked"] = dict(assessed=int(np.sum(times[SEED:] <= accepted)),
                            near_until_goal=sum(len(c) for t, c in zip(times[SEED:], near[SEED:]) if t <= accepted),
                            first_late_scan=first+1, late_hits=sum(bool(len(c)) for c in near),
                            first_late_after_done_s=round(float(times[first]-done["pc_ns"])/1e9, 3))
    for name, d in (("static", static), ("c1", c1)):
        require(d["mode"] == "PC_ONLY" and d["ack"] == "synthetic" and d["costmaps"]["mode"] == name
                and d["status"] == "CANCELED" and d["cause"] == "cancel" and len(d["sets"]) == 10
                and d["release"].startswith("BV,RELEASE,") and d["canceled_at"]["playback_ns"] < done["pc_ns"]
                and np.linalg.norm(np.array(d["path_xy"][-1])-d["goal_xy_yaw_deg"][:2]) < .001,
                "preview result")
        events = [d["accepted_at"], *[item["observed_at"] for item in d["sets"]],
                  d["released_at"], d["canceled_at"]]
        # The last SET and RELEASE can run on the same /clock tick. Check wire order too.
        clock = [e["playback_ns"] for e in events]
        frames = [d["run"], *[item["frame"] for item in d["sets"]], d["release"]]
        require(np.all(np.diff(clock[:-2]) > 0) and clock[-3] <= clock[-2] < clock[-1]
                and all(f",q={q}," in frame for q, frame in enumerate(frames, 1)), "event order")
        for sensor in ("scan_ns", "wheel_ns", "imu_ns", "odom_ns"):
            stamps = [event[sensor] for event in events]
            require(np.all(np.diff(stamps) >= 0) and stamps[-2] > stamps[0], "stale "+sensor)
        report[name] = dict(path=len(d["path_xy"]), sets=len(d["sets"]), status=d["status"])
    with np.load(BASE/"static/before.npz") as base, np.load(BASE/"c1/before.npz") as new:
        for key in ("global", "local"):
            gap = abs(static["costmaps"]["before"][key]-c1["costmaps"]["before"][key])
            require(gap <= 10_000_000, "cost snapshot skew")
            result = compare(room, base[key], new[key], xy)
            start = int(base[key][tuple(cell(xy)[::-1])])
            require(result["added_in_23cm"] == 0 and result["start"] == start < 253, "start cost")
            report["static"][key] = start
            report["c1"][key] = result
    return report


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2, allow_nan=False))
