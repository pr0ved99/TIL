"""Audit recorded Nav2 actions, native DV1 sessions and Gazebo. Never opens a robot endpoint."""
import argparse
from bisect import bisect_right
import json
from pathlib import Path
import sys
from unittest.mock import patch
from uuid import UUID

import numpy as np

from analyze_goal60 import check, contract, original, pose_error, request_check, trace30
from compare_goal60 import verify_inputs
from drive_converter import Identity, ros2_set
from drive_wire import checksum, decode_set
from goal60 import BASELINE, HARNESS, LOG, goal, variant
from ros2_drive import MM_PER_COUNT

HERE = LOG/"2027-01-02_nav2_session"
TRAVEL = LOG/"2027-01-02_nav2_travel"
CASES = dict(arrive="succeeded", cancel="cancel", progress="failed", distance="controller_stop")
OUTCOMES = {**CASES, "travel": "succeeded"}
MS = 1_000_000


def fields(line):
    body, crc = line.rsplit(",", 1)
    check(crc == checksum(body.encode("ascii")).decode("ascii"), "bad UART checksum")
    row = line.split(",")
    check(row[1:6] == ["DV1", "R", "00000063", "0000000B", "00000001"], "foreign owner")
    return row


def transfers(data, samples, cut, fault):
    """Match each ACK to the original ROS sample and the corresponding UART command."""
    targets, ages = [(0, 0)], []
    last_stamp = 320*MS
    txs = {}
    for q, (ws, uart) in enumerate(zip(data["ws"], data["uart"], strict=True), 1):
        tick, frame, ack, ok, source = ws
        sent, line = uart
        row = fields(line)
        tx = int(row[6], 16)
        check(ack == q and ok is True and sent == tick and tx == 71+q, "command order")
        txs[tx] = (sent, row[-1])
        prefix = f"b=99,s=2,q={q},"
        if q == 1:
            check(tick == 0 and frame.startswith("BV,DV1_RUN,"+prefix+"k=2,v=WGIFF")
                  and source is None and row[0] == "BEGIN" and row[8:-1] ==
                  "G,I,150,180,100,200,150,150,180,100,200,150,250,20,AUT,AUT".split(","),
                  "invalid start")
        elif not fault and q == len(data["ws"]):
            check(frame == "BV,RELEASE,"+prefix+"sel=1" and source is None
                  and row[0] == "END" and row[7] == "RELEASE" and cut <= tick <= cut+5,
                  "invalid release")
        else:
            check(row[0] == "SET" and tick < cut and source, "unexpected or late SET")
            stamp, velocity = source
            check(stamp > last_stamp and (stamp-320*MS, velocity) in samples, "unmatched ROS velocity")
            last_stamp = stamp
            age = ((320+tick)*MS-stamp+MS-1)//MS
            expected = ros2_set(Identity("ros2", 99, 11, 1), q-1, 0, age, velocity,
                                mm_per_count=MM_PER_COUNT)
            _, ids, budget, l, r, _ = decode_set((line+"\n").encode())
            check(0 <= age < 200 and 0 < budget <= 200-age and ids[4] == q-1 and expected
                  and (l, r) == (expected.left_cps, expected.right_cps)
                  and frame.startswith("BV,DV1_SET,"+prefix+"k=")
                  and frame.endswith(f",sel=1,l={l},r={r},age={age}"), "SET mismatch")
            ages.append(age)
            targets.append((l, r))
    check(ages and data["idle"]["k44"] == 2 and not data["idle"]["owner"], "missing ticket")
    return targets, txs, max(ages)


def feedback(data, txs, targets, cut, fault, *, travel=False):
    """A SET in flight at a distance trip need not have reached the STM32."""
    replies, end = [], []
    accepted = applied = 0
    for ordinal, (t, line) in enumerate(data["feedback"], 1):
        row = fields(line)
        sent, crc = txs[int(row[6], 16)]
        a, p = (int(x, 16) for x in row[10:12])
        check(row[0] == "FEEDBACK" and row[8] == crc and sent < t and int(row[9], 16) == ordinal
              and accepted <= a < len(targets) and applied <= p <= a, "unmatched FEEDBACK")
        accepted, applied = a, p
        replies.append((t, p))
        if row[13] != "NONE":
            end.append((t, row))
    (off, first), (still, last) = end
    reason = "FAULT" if fault else "RELEASE"
    check(first[6:9] == [last[6], "E" if fault else "A", last[8]] and last[7] == "E"
          and first[10:12] == last[10:12] and first[12:14] == ["OUTPUT_OFF", reason]
          and last[12:14] == ["STOPPED", reason] and 0 < applied <= accepted
          and data["stm_stop"] == [off, "distance" if fault else "dv_end"], "wrong stop reason")
    if fault:
        check(off <= cut < still and int(first[6], 16) == 72+accepted
              and txs[max(txs)][0] < off, "late fault command")
    else:
        check(accepted == len(targets)-1 and int(first[6], 16) == max(txs)
              and cut <= off <= cut+10, "unmatched END")
    (terminal, view), (retired, idle) = data["views"][-1], data["after_close"]
    check(data["views"][0][1]["phase"] == "LINK" and view["owner"] == 2
          and view["source"] == "ros2" and view["control"] == 1 and view["state"] == "STOPPED"
          and view["phase"] == ("LINK_ABORTED" if fault else "LINK_OK")
          and view["reason"] == reason and (view["accepted"], view["applied"]) == (accepted, applied)
          and view["still"][1]-view["still"][0] == 100
          and off < still <= terminal < retired <= data["observed_ms"]-500
          and idle["phase"] == "WAIT" and idle["owner"] == 0 and idle["session"] == 1
          and all(v["fresh"] and not any(v[k] for k in ("left", "right", "lc", "rc"))
                  for v in (view, idle)), "missing owner retirement or stop")
    counts = list(map(int, view["counts"]))
    if travel:
        check(len(counts) == 2 and min(counts) > 2100, "both tracks must cross the bench limit")
    else:
        check((max(map(abs, counts)) >= 2100) == fault, "unexpected distance guard")
    pwm = data["pwm"]
    check(pwm[0] == [0, 0, 0] and all(0 <= p <= 180 for _, *pair in pwm for p in pair)
          and any(l and r for _, l, r in pwm) and pwm[-1][0] <= off and pwm[-1][1:] == [0, 0],
          "invalid motor output")
    check(all(a[0] <= b[0] for rows in (replies, pwm) for a, b in zip(rows, rows[1:])),
          "unordered state")
    return replies, dict(accepted=accepted, applied=applied, counts=counts, off_ms=off,
                         stopped_ms=still, terminal_ms=terminal, owner_free_ms=retired,
                         reason=reason, phase=view["phase"])


def audit_clock(rows, gazebo, run, projected):
    # Preserve the raw smooth, delayed, output and receive rows. Only the expected
    # pre-cut velocity changes, and a controller stop can also cancel the action.
    path = HARNESS/"audit.py"
    code = variant(path, "d118abcfdd615bc15371cd4f428b01a685036ec1d78391f53058aadab50279f8", {
        "out['value']==r['value']": "out['value']==projected[out['mono_ns']]",
        "cancel=run['mode']=='cancel'\n    cut=": "cancel=run['latched_reason']=='cancel'\n    cut=",
    })
    scope = dict(__file__=str(path), __name__="session_audit", projected=projected)
    with patch.object(sys, "path", sys.path.copy()):
        exec(code, scope)
    return scope["clocks"](rows, gazebo, run)


def session_check(data, rows, run, case):
    fault = case == "distance"
    begin = data["accepted_ns"]
    events = {r["kind"]: r["sim_ns"] for r in rows}
    check(UUID(hex=data["goal"]).int and begin == events["accepted"]
          and data["result"] == [events["result"], run["status"], run["code"]]
          and data["stop_ns"] == events[run["latched_reason"]] and data["cause"] == OUTCOMES[case]
          and data["returned"] is (not fault) and data["abort"] == ("FAULT" if fault else None),
          "action/session mismatch")
    cut = (data["stop_ns"]-begin)//MS
    samples = [(r["sim_ns"]-begin, r["value"]) for r in rows if r["kind"] == "smooth"]
    targets, txs, max_age = transfers(data, samples, cut, fault)
    replies, result = feedback(data, txs, targets, cut, fault, travel=case == "travel")
    output = {}
    frames = [(rows[i-1], r) for i, r in enumerate(rows) if r["kind"] == "out_forward"]
    times = [t for t, _ in replies]
    pwm_times = [t for t, *_ in data["pwm"]]
    for (src, dest), (ns, seq, l, r) in zip(frames, data["published"], strict=True):
        tick = (ns-begin)//MS
        k = bisect_right(times, tick)-1
        check(ns == src["sim_ns"] == dest["sim_ns"] and src["kind"] == "smooth"
              and seq == (replies[k][1] if k >= 0 else 0), "unverified applied target")
        pwm = data["pwm"][bisect_right(pwm_times, tick)-1][1:]
        expected = [g if p*g > 0 and any(src["value"]) else 0 for g,p in zip(targets[seq], pwm)]
        check([l, r] == expected, "output not based on applied target")
        output[dest["mono_ns"]] = [(l+r)*MM_PER_COUNT/2000, 0., 0., 0., 0., (r-l)*MM_PER_COUNT/233]
    return dict(**result, sets=len(targets)-1, max_input_age_ms=max_age, cut_ms=cut), output


def trial(folder, case, baseline, radius):
    read = original.read
    run, _, _, _, estimate, _, _ = trace30(folder)
    target = goal(15 if case == "arrive" else 60)
    contract(folder, run, baseline, 30, dv1_progress_mm=500 if case == "progress" else 200,
             delayed_cancel=case == "cancel", force_abort=case == "progress")
    request_check(folder, run, target, progress_abort=case == "progress",
                  cancelled=case in ("cancel", "distance"))
    rows = read(folder/"timeline.json")
    session = read(folder/"session.json")
    result, projected = session_check(session, rows, run, case)
    clocks = audit_clock(rows, read(folder/"gazebo_command.json"), run, projected)
    cmd, odom, world = (np.asarray(read(folder/(name+".json"))) for name in ("command","odom","world"))
    check(np.array_equal(cmd[:, 1:], [r["value"] for r in rows if r["kind"] == "final"])
          and np.allclose(cmd[:, 0], [r["sim_ns"]/1e9 for r in rows if r["kind"] == "final"],
                          atol=1e-9, rtol=0), "output timeline mismatch")
    # A STOP and its echo can share one /clock stamp. Use callback order for
    # the pre-cancel motion check, then the common continuous rest checks.
    if case == "cancel":
        cut, = [r for r in rows if r["kind"] == "cancel"]
        prior = [r for r in rows if r["kind"] == "final" and r["mono_ns"] < cut["mono_ns"]][-1]
        check(prior["value"][0] > .03 and cut["sim_ns"]-prior["sim_ns"] < 120*MS
              and 2-1e-7 <= run["events"]["cancel"]-run["events"]["send"] < 2.1,
              "cancellation was not during motion")
    end, stop = original.previous.terminal(cmd, odom, world, run["events"], cancel=False)
    check(original.room.distance(world[:, 1:3]) > radius, "blocked cell")
    length = float(np.linalg.norm(np.diff(world[:, 1:3], axis=0), axis=1).sum())
    result.update(goal_cm=15 if case == "arrive" else 60, status=run["status"], code=run["code"],
                  duration_ms=(session["result"][0]-session["accepted_ns"])//MS,
                  distance_mm=round(length*1000, 3), drift_mm=stop["drift_mm"],
                  world=pose_error(end, target, run["tolerances"]),
                  estimate=pose_error(estimate[-1], target, run["tolerances"]),
                  delayed_blocked=clocks["delayed_blocked"], zeros=clocks["zero_observations"],
                  post_nonzero=clocks["post_gazebo_nonzero"])
    return result


def comparison(root, *, travel=False):
    if not __debug__:
        raise RuntimeError("Archived checks require assertions")
    cases = ("travel",) if travel else CASES
    verify_inputs(root, groups=cases)
    radius = original.setup()
    baseline = original.read(BASELINE/"run.json")
    return {case: trial(root/case, case, baseline, radius) for case in cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?")
    parser.add_argument("--travel", action="store_true", help="audit the 60 cm ROS ground run")
    args = parser.parse_args()
    root = args.root or (TRAVEL if args.travel else HERE)
    print(json.dumps(comparison(root, travel=args.travel), indent=2, allow_nan=False))
