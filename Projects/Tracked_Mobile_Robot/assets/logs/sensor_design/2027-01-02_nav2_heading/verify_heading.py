"""Rebuild the ROOM-02 heading comparison from recorded data only."""
from bisect import bisect_left
import gzip
import json
import math
from pathlib import Path
import sys
from uuid import UUID

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/"05_ROS2_Integration/bench/nav2_first_goal"))
from analyze_nav2_session import MS, check, fields, goal
from nav2_sensors import LIMIT_NS

REF = json.loads((HERE.parent/"2027-01-02_room02_rviz/preview.json").read_text())
WEIGHT = HERE.parent/"2027-01-02_nav2_dv1_motion/profiles/weight.yaml"
OFFSETS = (-10, -5, 0, 5, 10)


def read(name, suffix=".json"):
    with gzip.open(HERE/"runs"/(name+suffix+".gz"), "rt") as src:
        return src.read()


def at_feedback(trace, stamp):
    times = [v[0] for v in trace]
    check(all(a < b for a, b in zip(times, times[1:])), "unordered model")
    i = bisect_left(times, stamp)
    check(0 < i < len(trace) and times[i]-times[i-1] <= 150*MS, "unbracketed pose")
    left, right = trace[i-1], trace[i]
    w = (stamp-left[0])/(right[0]-left[0])
    return [a + w*(b-a) for a, b in zip(left[3:5], right[3:5])]


def commands(d):
    # A PC/ESP ACK does not prove STM32 applied the command.
    updates = []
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
            pair = [int(row[9]), int(row[10])]
            check(f",l={pair[0]},r={pair[1]}," in frame and max(map(abs, pair)) <= 500
                  and 0 < int(row[8]) <= 200-age and src[0] == newest <= now
                  and abs(age-(now-newest)/MS) < 1, "SET budget or velocity")
            check(all(sensors[k] in d["headers"][k] and 0 <= now-sensors[k] <= limit
                      for k, limit in LIMIT_NS.items()), "sensor age")
            updates.append((t, pair, age))
    return updates


def stop(name, d, updates):
    replies = [(t, fields(line)) for t, line in d["feedback"]]
    (off, first), (still, final) = [(t, row) for t, row in replies if row[13] != "NONE"]
    reason = final[13]
    accepted, applied = (int(n, 16) for n in final[10:12])
    v = d["views"][-1][1]
    check(first[12:14] == ["OUTPUT_OFF", reason] and final[12] == "STOPPED"
          and first[10:12] == final[10:12] and 0 < applied <= accepted <= len(updates)
          and off < still and v["state"] == "STOPPED" and v["reason"] == reason
          and v["phase"] == "LINK_OK" and v["accepted"] == accepted and v["applied"] == applied
          and not any(v[k] for k in ("left", "right", "lc", "rc"))
          and list(map(int, v["counts"])) == d["model"][-1][1:3], "stop or counts")
    pwm = d["pwm"]
    zero = pwm[-1][0]
    check(pwm[-1][1:] == [0, 0] and zero <= off and any(pwm[-2][1:])
          and max(max(abs(l), abs(r)) for t, l, r in pwm) <= 180, "PWM")
    bt, controller, test = [read(name, "-"+s+".log") for s in ("bt_navigator", "controller_server", "test")]
    success = d.get("result") == [4, 0]
    extra = {}
    if success:
        check("Goal succeeded" in bt and "Reached the goal!" in controller and "1 passed" in test
              and d["cause"] == "succeeded" and d["arrived"] and d["returned"] and not d["abort"]
              and d["after_close"][1]["owner"] == 0 and reason == "RELEASE" and accepted == len(updates)
              and d["stm_stop"] == [off, "dv_end"] and len(d["ws"]) == accepted+2, "arrival")
    else:
        check("Goal canceled" in bt and "unexpected session termination" in test
              and d["cause"] == "controller_stop" and reason == "TIME_LIMIT"
              and off-pwm[1][0] == 20000 and d["stm_stop"] == [off, "time"]
              and "after_close" not in d and not d["returned"] and v["owner"] == 2
              and len(d["ws"]) == len(updates)+1, "timeout or missing failure evidence")
        # Count only acknowledged STM32 targets. Exclude the last in-flight frame.
        tail = [(t, p) for t, p, _ in updates[:accepted] if t+5 >= zero]
        signs = [tuple((x > 0)-(x < 0) for x in p) for t, p in tail]
        check(tail[0][0]+5 == zero and all(any(p) for t, p in tail)
              and any(v and v*p <= 0 for v, p in zip(tail[0][1], pwm[-2][1:]))
              and all(int(row[11], 16) == applied for t, row in replies if t >= zero),
              "last zero interval")
        extra = dict(first_target_at_zero=tail[0][1], prior_pwm=pwm[-2][1:],
                     later_accepted=len(tail)-1, sign_changes=sum(a != b for a, b in zip(signs, signs[1:])),
                     progress_failed="Failed to make progress" in controller)
    return dict(nav2_arrived=success, reason=reason, return_confirmed=d["returned"],
                accepted=accepted, applied=applied, last_pwm_zero_ms=zero, output_off_ms=off,
                stopped_ms=still, zero_until_off_ms=off-zero,
                peak_age_ms=max(row[2] for row in updates), **extra)


def audit(name, d, origin):
    trace = d["model"]
    check(d["origin"] == origin and trace[0][1:] == [0, 0, origin["x"], origin["y"], origin["yaw"]]
          and d["case"] == "weight" and d["target"] == goal() == REF["goal_xy_yaw_deg"]
          and d["map_sha256"] == REF["map_sha256"], "geometry")
    result = stop(name, d, commands(d))
    target = d["target"][:2]
    last = d["navigation"][-1]
    at = at_feedback(trace, last[0])
    xy = trace[-1][3:5]
    error = math.dist(xy, target)
    yaw = math.remainder(trace[-1][5]-math.radians(d["target"][2]), 2*math.pi)
    if result["nav2_arrived"]:
        check(d["error_m"] == error, "archived distance")
    def mm(value):
        return round(value*1000, 2)
    return dict(offset_deg=d["yaw_offset_deg"], heading_deg=round(math.degrees(origin["yaw"]), 3),
                **result, nav_feedback_mm=mm(math.dist(last[1:3], target)),
                model_at_feedback_mm=mm(math.dist(at, target)), simultaneous_gap_mm=mm(math.dist(last[1:3], at)),
                later_displacement_mm=mm(math.dist(at, xy)), final_mm=mm(error),
                dx_mm=mm(xy[0]-target[0]), dy_mm=mm(xy[1]-target[1]),
                best_sample_mm=mm(min(math.dist(row[3:5], target) for row in trace)),
                yaw_error_deg=round(math.degrees(yaw), 2), within_30_mm=error <= .03,
                within_yaw=abs(yaw) <= .12)


def verify():
    cfg = yaml.safe_load(WEIGHT.read_text())["controller_server"]["ros__parameters"]
    critic = cfg["FollowPath"]["PathAngleCritic"]
    checker = cfg["general_goal_checker"]
    check([critic[k] for k in ("threshold_to_consider", "max_angle_to_furthest", "cost_weight")]
          == [.05, .1, 4.] and checker["xy_goal_tolerance"] == .03
          and checker["yaw_goal_tolerance"] == .12, "changed profile")
    base = yaml.safe_load((HERE/"profiles/amcl-p00.yaml").read_text())
    results, ids = {}, set()
    for delta in OFFSETS:
        tag = ("m" if delta < 0 else "p")+f"{abs(delta):02d}"
        origin = REF["initial_pose"].copy()
        origin["yaw"] += math.radians(delta)
        base["amcl"]["ros__parameters"]["initial_pose"] = origin
        check(base == yaml.safe_load((HERE/"profiles"/f"amcl-{tag}.yaml").read_text()), "AMCL")
        for i in range(1, 4):
            name = f"{tag}_{i}"
            d = json.loads(read(name))
            uid = UUID(d["goal"])
            check(uid.int and uid not in ids and d["yaw_offset_deg"] == delta, "run identity")
            ids.add(uid)
            results[name] = audit(name, d, origin)
    return results


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
