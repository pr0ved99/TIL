"""Recheck saved Nav2 actions, native DV1 frames, stops and map geometry offline."""
import gzip
import json
import math
from pathlib import Path
import sys
from uuid import UUID

import numpy as np
from PIL import Image
import yaml

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"2027-01-02_nav2_heading"
sys.path.insert(0, str(OLD))
from verify_heading import REF, LIMIT_NS, MS, check, fields, goal, read as old_read

TAGS = dict(m10=-10, m05=-5, p00=0, p05=5, p10=10)
CUTS = ("cancel", "imu", "odom", "scan", "wheel")
ROOM = HERE.parent/"2026-12-14_room_02/review"


def read(name, suffix=".json"):
    with gzip.open(HERE/"runs"/(name+suffix+".gz"), "rt") as inp:
        return inp.read()


def static_cells():
    # Include unknown pixels and the occupied cells seen in both measured costmaps.
    meta = yaml.safe_load((ROOM/"room.yaml").read_text())
    check(meta["resolution"] == .05 and meta["origin"][2] == 0., "room grid")
    pgm = np.array(Image.open(ROOM/meta["image"]))[::-1]
    with np.load(HERE.parent/"2027-01-02_room02_rviz/before.npz") as m:
        check(m["global"].shape == m["local"].shape == pgm.shape, "costmap shape")
        blocked = (pgm != 254) | (m["global"] >= 254) | (m["local"] >= 254)
    centers = np.argwhere(blocked)[:, ::-1] * .05 + .025 + meta["origin"][:2]
    return centers, np.array(meta["origin"][:2]), np.array(pgm.shape[::-1])*.05


def clearance(trace, grid):
    # Distance to closed cell squares, minus half a segment for linear interpolation.
    centers, origin, size = grid
    xy = np.array([row[3:5] for row in trace])
    edge = min((xy-origin).min(), (origin+size-xy).min())
    step = np.linalg.norm(np.diff(xy, axis=0), axis=1).max()
    lower = edge
    for i in range(0, len(xy), 32):
        delta = np.maximum(0, np.abs(xy[i:i+32, None, :]-centers)-.025)
        lower = min(lower, np.sqrt(np.min(np.einsum("ijk,ijk->ij", delta, delta))))
    return math.floor(1000*(lower-step/2-.234516))


def profiles():
    def load(name):
        return yaml.safe_load((HERE/"profiles"/(name+".yaml")).read_text())
    base = load("pursuit")
    p = base["controller_server"]["ros__parameters"]
    f, g = p["FollowPath"], p["general_goal_checker"]
    check(f["plugin"].endswith("::RegulatedPurePursuitController") and f["use_collision_detection"]
          and not f["allow_reversing"] and f["lookahead_dist"] == .28
          and g["xy_goal_tolerance"] == .03 and g["yaw_goal_tolerance"] == .12, "RPP baseline")
    g["xy_goal_tolerance"] = .015
    check(base == load("pursuit15"), "arrival criterion")
    f["lookahead_dist"] = .45
    check(base == load("pursuit45"), "lookahead")
    nav = yaml.safe_load((HERE.parent/"2027-01-02_nav2_dv1_motion/profiles/navigator.yaml").read_text())
    nav["bt_navigator"]["ros__parameters"]["default_cancel_timeout"] = 100
    check(nav == load("navigator100"), "BT cancel wait")


def replay():
    results = {}
    for f in sorted((HERE/"replay").glob("*.json")):
        d = json.loads(f.read_text())
        t, v = d["terminal"]
        check(v["state"] == "STOPPED" and d["observer"][0] >= t and d["observer"][1]["owner"] == 0,
              "replay close")
        if f.stem == "expiry":
            check(v["reason"] == "TARGET_EXPIRED" and d["outcome"] == "controller_abort", "expiry")
            continue
        old = json.loads(old_read(f.stem))
        check(v == old["views"][-1][1] and v["reason"] == "TIME_LIMIT", "replayed stop")
        ts = d["transitions"]
        check(ts[0] == [old["pwm"][-1][0], "ZERO"] and d["off"] == old["stm_stop"][0], "interval")
        intervals = [(state, end-start) for (start, state), (end, _) in
                     zip(ts, ts[1:]+[[d["off"], None]])]
        totals = {k: sum(ms for s, ms in intervals if s == k) for k in ("ZERO", "REST")}
        waits = [ms for s, ms in intervals if s == "REST"]
        restarts = sum(s == "ZERO" for _, s in ts[1:])
        check(totals == d["ms"] and restarts == d["restarts"] and max(waits) < 400, "phase")
        results[f.stem] = dict(ms=totals, restarts=restarts, longest_rest_ms=max(waits))
    check(set(results) == {f"p{n:02}_{i}" for n in (5, 10) for i in range(1, 4)}, "reversal matrix")
    return results


def check_frames(d):
    # DV1 age is rounded up when the PC creates the frame. The fixture logs the
    # wall clock on write, later. Require the remaining UART TTL to fit both.
    ages, gaps = [], []
    for q, (ws, uart, event) in enumerate(zip(d["ws"], d["uart"], d["events"], strict=True), 1):
        t, frame, ack, ok, src = ws
        now, newest, sensors = event
        row = fields(uart[1])
        check(t == uart[0] and ok is True and ack == q and int(row[6], 16) == 71+q, "order")
        if q == 1:
            check(t == 0 and row[0] == "BEGIN" and row[8:-1] ==
                  "G,I,150,180,100,200,150,150,180,100,200,150,250,20,AUT,AUT".split(","), "profile")
        elif row[0] == "END":
            check(q == len(d["ws"]) and row[7] == "RELEASE" and "BV,RELEASE," in frame, "END")
        else:
            check(row[0] == "SET" and int(row[7], 16) == q-1, "target seq")
            age = int(frame.rsplit("age=", 1)[1])
            ttl = int(row[8])
            left, right = int(row[9]), int(row[10])
            check(f",l={left},r={right}," in frame and max(abs(left), abs(right)) <= 500
                  and src[0] == newest <= now and age >= 0, "target")
            actual = (now-newest)/MS
            check(0 < ttl <= 200-max(actual, age) and actual-age > -1, "target TTL")
            check(all(sensors[k] in d["headers"][k] and 0 <= now-sensors[k] <= limit
                      for k, limit in LIMIT_NS.items()), "stale sensor")
            ages.append(age)
            if actual-age >= 1:
                gaps.append([t, age, round(actual, 3), ttl])
    return len(ages), max(ages), gaps


def audit(name, d, grid):
    case, label = name.split("-", 1)
    ack = label.startswith("ack_")
    tag = label.split("_")[0]
    if tag not in TAGS:
        tag = label[-3:] if label.startswith("gain_") else "p00"
    origin = REF["initial_pose"].copy()
    origin["yaw"] += math.radians(TAGS[tag])
    trace = d["model"]
    check(d["origin"] == origin and trace[0][1:] == [0, 0, origin["x"], origin["y"], origin["yaw"]]
          and d["case"] == case and d["target"] == goal() == REF["goal_xy_yaw_deg"]
          and d["map_sha256"] == REF["map_sha256"] and d["costmaps"]["mode"] == "c1"
          and d["yaw_offset_deg"] == TAGS[tag], "geometry")
    check(all(a[0] < b[0] for a, b in zip(trace, trace[1:])), "non-monotonic poses")
    gains = {"1": [1.2586, 1.2406], "-1": [1.2738, 1.2618]}
    check(d.get("gains") == (gains if label.startswith("gain_") else None), "encoder scaling")
    sets, peak, gaps = check_frames(d)
    replies = [(t, fields(line)) for t, line in d["feedback"]]
    (off, first), (still, final) = [(t, row) for t, row in replies if row[13] != "NONE"]
    reason = final[13]
    accepted, applied = (int(n, 16) for n in final[10:12])
    v = d["views"][-1][1]
    check(first[12:14] == ["OUTPUT_OFF", reason] and final[12] == "STOPPED"
          and first[10:12] == final[10:12] and 0 < applied <= accepted <= sets
          and off < still and v["state"] == "STOPPED" and v["reason"] == reason
          and v["accepted"] == accepted and v["applied"] == applied
          and not any(v[k] for k in ("left", "right", "lc", "rc"))
          and list(map(int, v["counts"])) == trace[-1][1:3], "stop or counts")
    pwm = d["pwm"]
    start = pwm[1][0]
    check(pwm[0] == [0, 0, 0] and any(pwm[1][1:]) and pwm[-1][1:] == [0, 0]
          and all(a[0] <= b[0] for a, b in zip(pwm, pwm[1:])) and pwm[-1][0] <= off
          and off-start <= 20000 and max(max(abs(l), abs(r)) for _, l, r in pwm) <= 180, "PWM")
    bt, controller, test = [read(name, "-"+s+".log") for s in ("bt_navigator", "controller_server", "test")]
    success = d.get("result") == [4, 0]
    error = math.dist(trace[-1][3:5], d["target"][:2])
    yaw = math.remainder(trace[-1][5]-math.radians(d["target"][2]), math.tau)
    interrupt = label.split("_")[1] if label.startswith(("stop_", "ack_")) and label != "ack_pass" else None
    check(d.get("interrupt") == interrupt, "interruption")
    owner_zero = None
    until_release = None
    if reason == "TARGET_EXPIRED":
        check(name == "pursuit15-m10_3" and v["phase"] == "LINK_ABORTED"
              and not d["returned"] and "after_close" not in d and "result" not in d
              and d["stm_stop"] == [off, "target_expired"] and d["abort"] == reason, "expiry")
    else:
        owner_zero, cleared = d["after_close"]
        check(cleared["owner"] == 0 and owner_zero >= still and d["observed_ms"] >= owner_zero+600
              and v["phase"] == "LINK_OK" and error == d["error_m"], "closure")
        if reason == "TIME_LIMIT":
            check(off-start == 20000 and not d["returned"] and d["cause"] == "controller_stop"
                  and d["result"] == [5, 0] and not d["arrived"] and d["outcome"] == "time_limit"
                  and d["stm_stop"] == [off, "time"] and len(d["ws"]) == sets+1, "limit")
        else:
            check(reason == "RELEASE" and d["returned"] and not d["abort"] and accepted == sets
                  and d["stm_stop"] == [off, "dv_end"] and len(d["ws"]) == sets+2
                  and off >= d["ws"][-1][0] and "1 passed" in test, "release")
            if interrupt:
                until_release = (d["events"][-1][0]-d["cut_ns"])/MS
                check(d["outcome"] == "canceled" and not d["arrived"] and d["result"] == [5, 0]
                      and d["canceled"] and "Goal canceled" in bt and "Cancellation was successful" in controller
                      and until_release >= 0 and d["cause"] ==
                      ("cancel" if interrupt == "cancel" else interrupt+"_stale"), "cancel")
                if interrupt != "cancel":
                    now, _, stamps = d["events"][-1]
                    check(stamps[interrupt] <= d["cut_ns"] and
                          now-stamps[interrupt] >= LIMIT_NS[interrupt], "sensor cut")
            else:
                check(success and d["cause"] == "succeeded" and d["arrived"]
                      and "Goal succeeded" in bt and "Reached the goal!" in controller, "arrival")
    within = error <= .03 and abs(yaw) <= .12
    return dict(offset=TAGS[tag], nav2_success=success, within=within, reason=reason, cause=d["cause"],
                distance_mm=round(1000*error, 2), yaw_deg=round(math.degrees(yaw), 3),
                clearance_mm=clearance(trace, grid), n_set=sets, peak_age_ms=peak, age_gaps=gaps,
                off_ms=off, output_span_ms=off-start, stopped_ms=still, owner_zero_ms=owner_zero,
                pc_release=d["returned"], cut_to_release_ms=None if until_release is None else round(until_release, 2),
                release_to_off_ms=off-d["ws"][-1][0] if d["returned"] else None,
                bt_cancel_error="Failed to get result for follow_path" in bt)


def verify():
    profiles()
    missed = json.loads(read("pursuit45-missed"))
    check(not any(missed[k] for k in ("ws", "uart", "pwm", "views", "feedback"))
          and "map or AMCL unavailable" in read("pursuit45-missed", "-test.log"), "startup")
    samples = [f"{tag}_{n}" for tag in TAGS for n in (1, 2, 3)]
    groups = {"pursuit": [f"pursuit-{tag}_1" for tag in ("m10", "p00", "p10")],
              "pursuit15": ["pursuit15-"+s for s in samples],
              "pursuit45": ["pursuit45-"+s for s in samples],
              "gain": ["pursuit45-gain_"+tag for tag in TAGS],
              "stop": ["pursuit45-stop_"+kind for kind in CUTS],
              "ack": ["pursuit45-ack_"+kind for kind in CUTS],
              "pass": ["pursuit45-ack_pass"]}
    ids, runs, grid = set(), {}, static_cells()
    for group, names in groups.items():
        for name in names:
            d = json.loads(read(name))
            uid = UUID(d["goal"])
            check(uid.int and uid not in ids, "action identity")
            ids.add(uid)
            runs[name] = r = audit(name, d, grid)
            if group in ("pursuit45", "gain", "pass"):
                check(r["nav2_success"] and r["within"] and r["clearance_mm"] > 0, "candidate miss")
            if group == "ack":
                check(not r["bt_cancel_error"], "missing FollowPath cancel result")
    check({x.name for x in (HERE/"runs").glob("*.json.gz")} ==
          {s+".json.gz" for s in [*runs, "pursuit45-missed"]}, "unlisted trials")
    return dict(reversals=replay(), groups=groups, runs=runs)


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, ensure_ascii=False))
