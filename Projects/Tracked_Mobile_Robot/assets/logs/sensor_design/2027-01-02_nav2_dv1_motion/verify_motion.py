"""Recompute the archived ROOM-02 motion table offline. No ROS initialization."""
import gzip
import json
import math
from pathlib import Path
import re
import sys
from uuid import UUID

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/"05_ROS2_Integration/bench/nav2_first_goal"))
from analyze_nav2_session import MS, check, feedback, fields, goal, decode_set
from drive_converter import Identity, ros2_set
from nav2_sensors import LIMIT_NS
from ros2_drive import MM_PER_COUNT

NAMES = ("baseline", "reference", "angle", "weight", "weight2", "weight3", "cancel", "loss")


def read(name):
    with gzip.open(HERE/"runs"/(name+".json.gz")) as f:
        return json.load(f)


def settings():
    def config(name):
        return yaml.safe_load((HERE/"profiles"/(name+".yaml")).read_text())

    base = config("reference")
    server = base["controller_server"]["ros__parameters"]
    check(server["general_goal_checker"]["xy_goal_tolerance"] == .03, "unexpected tolerance")
    critic = server["FollowPath"]["PathAngleCritic"]
    check([critic[k] for k in ("threshold_to_consider", "max_angle_to_furthest", "cost_weight")]
          == [.5, 1., 2.], "unexpected reference")
    critic.update(threshold_to_consider=.05, max_angle_to_furthest=.1)
    check(base == config("angle"), "other changes to angle profile")
    critic["cost_weight"] = 4.0
    check(base == config("weight"), "other changes to weight profile")


def audit(name, d):
    ref = json.loads((HERE.parent/"2027-01-02_room02_rviz/preview.json").read_text())
    check(UUID(d["goal"]).int and d["target"] == goal() and d["map_sha256"] == ref["map_sha256"]
          and d["path"] and math.dist(d["path"][-1], goal()[:2]) < .001, "goal or map")
    check(d["case"] == ("weight" if name.startswith("weight") else name), "case mismatch")
    check(d["idle"]["phase"] == "WAIT" and not d["idle"]["owner"] and d["idle"]["k44"] == 2,
          "missing idle ticket")
    start = d["origin"]
    if name == "baseline":
        check([start["x"], start["y"], math.degrees(start["yaw"])] == goal(0), "baseline")
    else:
        check(start == ref["initial_pose"], "reference origin")
    interrupted = name in ("cancel", "loss")
    outcome, result = (("canceled", [5, 0]) if interrupted else
                       ("aborted", [6, 105]) if name == "reference" else ("arrived", [4, 0]))
    check(d["outcome"] == outcome and d["result"] == result and d["canceled"] == interrupted
          and d["arrived"] == (outcome == "arrived") and d["returned"] and not d["abort"],
          "action or release")
    expected_logs = {"arrived": ("Goal succeeded", "Reached the goal!"),
                     "canceled": ("Goal canceled", "Cancellation was successful"),
                     "aborted": ("Goal failed", "Failed to make progress")}
    for node, phrase in zip(("bt_navigator", "controller_server"), expected_logs[outcome]):
        with gzip.open(HERE/"runs"/f"{name}-{node}.log.gz", "rt") as src:
            check(phrase in src.read(), node+" result")
    # Check original velocity timestamps, signed wheel conversion and UART budgets.
    targets, txs, ages = [(0, 0)], {}, []
    previous = d["accepted_ns"]
    for q, (ws, uart, event) in enumerate(zip(d["ws"], d["uart"], d["events"], strict=True), 1):
        tick, frame, ack, accepted, sample = ws
        sent, line = uart
        when, newest, sensors = event
        row = fields(line)
        tx = int(row[6], 16)
        check(q == ack and accepted is True and tx == 71+q and sent == tick, "ACK or order")
        txs[tx] = sent, row[-1]
        check(set(sensors) == set(LIMIT_NS) and all(t in d["headers"][k] for k, t in sensors.items()),
              "unmatched sensor")
        if q == len(d["ws"]):
            check(frame == f"BV,RELEASE,b=99,s=2,q={q},sel=1" and row[0] == "END"
                  and row[7] == "RELEASE", "missing RELEASE")
            break
        check(all(0 <= when-sensors[k] <= limit for k, limit in LIMIT_NS.items()), "stale input")
        if q == 1:
            check(frame.startswith("BV,DV1_RUN,b=99,s=2,q=1,k=2,v=WGIFF") and tick == 0
                  and not sample and row[0] == "BEGIN" and row[8:-1] ==
                  "G,I,150,180,100,200,150,150,180,100,200,150,250,20,AUT,AUT".split(","), "RUN")
            continue
        ns, values = sample
        check(newest == ns and previous < ns <= when, "old velocity")
        previous = ns
        age = int(frame.rsplit("age=", 1)[1])
        check(0 <= age < 200 and -1 < (when-ns)/MS-age < 1, "input age at host write")
        projected = ros2_set(Identity("ros2", 99, 11, 1), q-1, 0, age, values, mm_per_count=MM_PER_COUNT)
        _, ids, budget, left, right, _ = decode_set((line+"\n").encode())
        check(re.fullmatch(rf"BV,DV1_SET,b=99,s=2,q={q},k=[1-9][0-9]*,sel=1,l={left},r={right},age={age}", frame)
              and ids[4] == q-1 and (left, right) == (projected.left_cps, projected.right_cps)
              and 0 < budget <= 200-age and max(abs(left), abs(right)) <= 500, "SET")
        targets.append((left, right))
        ages.append(age)
    release, last, hdr = d["events"][-1]
    scan_ms = (release-hdr["scan"])/MS
    if name == "loss":
        check(d["cause"] == "scan_stale" and scan_ms > 300 and release-last < 200*MS
              and hdr["scan"] < d["cut_ns"] < last and d["headers"]["scan"][-1] > release,
              "unproven scan loss")
    if name.startswith("weight"):
        check(d["error_m"] <= .03, "candidate exceeded position tolerance")
    if name == "cancel":
        check(d["cause"] == "cancel" and d["events"][-2][0] < d["cut_ns"] <= release, "late SET")
    end = d["ws"][-1][0]
    _, final = feedback(d, txs, targets, end, False, travel=not interrupted)
    check(all(l == r == 0 for t, l, r in d["pwm"] if t >= final["off_ms"]), "restarted")
    check(d["model"][-1][1:3] == final["counts"] and d["amcl_updates"] > 1, "model state")
    error = math.dist(d["model"][-1][3:5], goal()[:2])
    check(error == d["error_m"], "final position")
    return dict(outcome=outcome, result=result, **final, release_ms=end, peak_age_ms=max(ages),
                scan_age_ms=round(scan_ms, 3), velocity_age_ms=round((release-last)/MS, 3),
                nav_feedback_mm=round(1000*math.dist(d["navigation"][-1][1:3], goal()[:2]), 2),
                model_mm=round(error*1000, 2), within_30_mm=error <= .03)


if __name__ == "__main__":
    settings()
    print(json.dumps({k: audit(k, read(k)) for k in NAMES}, indent=2))
