"""Recheck the ROOM-02 arrivals from files only. No ROS nodes or Gazebo launch."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from unittest.mock import patch

import numpy as np
from nav2_msgs.action import NavigateToPose
from nav2_msgs.msg import Costmap
from rclpy.serialization import deserialize_message

from goal60 import BASELINE, HARNESS, SEED, dv1_twist, goal, params30, variant

sys.path.insert(0, str(HARNESS))
import audit as original


def check(valid, reason):
    if not valid:
        raise ValueError(reason)


def pose_error(p, target, tolerance):
    """Compare in SI units before rounding. Accept either sign of a wrapped yaw."""
    mm = math.dist(p[:2], target[:2])*1000
    angle = math.remainder(p[2]-math.radians(target[2]), 2*math.pi)
    return dict(mm=round(mm, 4), yaw_deg=round(math.degrees(angle), 4),
                within=bool(mm <= 1000*tolerance[0] and abs(angle) <= tolerance[1]))


def request_check(directory, run, target, *, progress_abort=False, cancelled=False):
    req = deserialize_message((directory/"goal.cdr").read_bytes(), NavigateToPose.Goal)
    result = deserialize_message((directory/"result.cdr").read_bytes(), NavigateToPose.Result)
    p = req.pose.pose.position
    q = req.pose.pose.orientation
    a = math.radians(target[2])/2
    check(req.pose.header.frame_id == "map" and not req.behavior_tree and
          np.allclose([p.x, p.y, p.z, q.x, q.y, q.z, q.w],
                      [*target[:2], 0., 0., 0., math.sin(a), math.cos(a)], rtol=0., atol=1e-9)
          and np.allclose(run["goal_xy_deg"], target, atol=1e-9, rtol=0.), "wrong destination")
    if cancelled:
        check(not progress_abort and run["code"] == result.error_code == 0
              and run["status"] == 5 and run["cancel_ack"] == 0 and run["cancel_matched"] is True
              and run["latched_reason"] == "cancel" and run["message"] == result.error_msg,
              "unexpected cancellation")
        return
    if progress_abort:
        from nav2_msgs.action import FollowPath
        check(run["code"] == result.error_code == FollowPath.Result.FAILED_TO_MAKE_PROGRESS
              and run["status"] == 6 and result.error_msg == run["message"]
              and run["latched_reason"] == "result"
              and "Failed to make progress" in (directory/"controller_server.log").read_text(),
              "expected an explicit progress abort")
        return
    check(run["code"] == result.error_code == 0 and run["status"] == 4
          and result.error_msg == run["message"] and run["latched_reason"] == "result",
          "navigation did not finish normally")


def node_names(graph):
    # The TF listeners append a process-specific hex suffix. Keep their count.
    return sorted(re.sub(r"^transform_listener_impl_[a-f0-9]+$", "transform_listener_impl", n)
                  for n in graph["nodes"])


def trace30(directory):
    # The archived 28th trial asserts 50 mm in its AMCL checks. Keep the
    # measurement model and the ROOM-02 setup from original.setup() intact.
    source = Path(original.audit28.__file__)
    code = variant(source, "ea7a5f96678a4cb18939b6716367a4d32f40bb10c2f887b0f454d638269059b3", {
        "run['tolerances']==[.05,.12]": "run['tolerances']==[.03,.12]",
    })
    ns = {"__file__": str(source), "__name__": "audit28_goal30"}
    with patch.object(sys, "path", sys.path.copy()):
        exec(code, ns)
    for key in ("SOURCE_DIGEST", "ORIGINAL", "ORIGIN", "CELL"):
        ns[key] = getattr(original.audit28, key)
    return ns["trace"](directory)


def contract(directory, run, baseline, xy_mm=50, *, dv1_progress_mm=None,
             delayed_cancel=False, force_abort=False):
    check(xy_mm in (30, 50), "unsupported tolerance")
    if dv1_progress_mm is None:
        check("dv1_progress" not in run, "unexpected DV1 mode")
    else:
        check(xy_mm == 30 and dv1_progress_mm in (500, 200)
              and run.get("dv1_progress") == [dv1_progress_mm/1000, 2.0 if force_abort else 10.0],
              "unexpected DV1 progress checker")
    if xy_mm == 30:
        check((directory/"precise_30mm.yaml").read_bytes() ==
              params30(dv1_progress_mm or 500, force_abort=force_abort),
              "controller file changed")
    grid = original.room
    check(run["sim_time"] and run["mode"] == ("cancel" if delayed_cancel else "arrive")
          and run["seed"] == SEED
          and run["map_sha256"] == grid.DIGEST and run["reference_sha256"] == grid.REF_HASH
          and run["bt_sha256"] == hashlib.sha256((original.OLD/"tree.xml").read_bytes()).hexdigest()
          and run["command"] == "/tmr27_sim/drive" and run["localization"] == "amcl"
          and run["versions"] == baseline["versions"] and run["tolerances"] == [xy_mm/1000, .12]
          and run["xy_override_m"] == xy_mm/1000 and run["delayed_test"] is delayed_cancel,
          "changed simulator or controller inputs")
    graph = run["graph"]
    check(graph["publishers"] == ["tmr27_trial"]
          and graph["subscribers"] == ["tmr27_bridge", "tmr27_trial"]
          and graph["smoother_output"] == "/tmr30_sim/smoothed"
          and graph["smoother_subscriber"] == "tmr27_trial"
          and not any("cmd_vel" in name for name in graph["topics"])
          and sorted(graph["topics"]) == sorted(baseline["graph"]["topics"])
          and node_names(graph) == node_names(baseline["graph"]), "changed ROS graph")
    for phase in ("before", "after"):
        m = deserialize_message((directory/(phase+".cdr")).read_bytes(), Costmap)
        meta = m.metadata
        check(m.header.frame_id == "map" and grid.GRID.shape == (meta.size_y, meta.size_x)
              and np.allclose([meta.origin.position.x, meta.origin.position.y, meta.resolution],
                              [*grid.ORIGIN, grid.CELL], rtol=0., atol=1e-6)
              and np.all(np.asarray(m.data).reshape(grid.GRID.shape)[grid.GRID == 0] == 254),
              "changed costmap")


def final_approach(cmd, odom, world):
    """Use simulation timestamps. Find the final uninterrupted zero and the first still sample."""
    active = np.flatnonzero(np.any(cmd[:, 1:] != 0., axis=1))
    check(len(active) and active[-1]+1 < len(cmd), "missing terminal zero")
    i = active[-1]+1
    zero = cmd[i, 0]
    check(np.all(cmd[:i, 1] >= 0.) and not np.any(cmd[active[0]:i, 1] == 0.), "interrupted forward run")
    limit = original.previous.STOP["max_abs_component"]
    moving = np.flatnonzero(np.max(abs(odom[:, 4:]), axis=1) > limit)
    check(len(moving) and moving[-1]+1 < len(odom), "no continuous rest")
    still = odom[moving[-1]+1, 0]
    check(still >= zero, "no post-zero rest sample")
    high = np.flatnonzero(cmd[:i, 1] >= .08)
    approach = cmd[high[-1]+1 if len(high) else active[0], 0]
    at_zero = np.array([np.interp(zero, world[:, 0], axis) for axis in world[:, 1:3].T])
    after = np.linalg.norm(world[world[:, 0] >= zero, 1:3]-at_zero, axis=1)
    return dict(zero_s=float(zero), still_s=float(still), first_move_s=float(cmd[active[0], 0]),
                below80_ms=round(1000*float(zero-approach), 3),
                last_mm_s=round(1000*float(cmd[i-1, 1]), 3),
                zero_to_still_ms=round(1000*float(still-zero), 3),
                max_after_zero_mm=round(float(after.max())*1000, 4))


def expected_dv1_output(timeline):
    """Project the upstream values for the old gate audit. Preserve actual outputs and times."""
    expected = []
    closed = False
    for event in timeline:
        if event["kind"] == "result":
            closed = True
        if event["kind"] == "smooth" and not closed:
            event = dict(event, value=list(dv1_twist(event["value"])))
        expected.append(event)
    return expected


def analyze(directory, target, radius, baseline, xy_mm=50, *, details=False,
            dv1_progress_mm=None, progress_abort=False):
    read = original.read
    trace = trace30 if xy_mm == 30 else original.audit28.trace
    run, rel, truth, _, est, scans, _ = trace(directory)
    contract(directory, run, baseline, xy_mm, dv1_progress_mm=dv1_progress_mm)
    request_check(directory, run, target, progress_abort=progress_abort)
    events = run["events"]
    timeline = read(directory/"timeline.json")
    audit_rows = expected_dv1_output(timeline) if dv1_progress_mm is not None else timeline
    timings = original.clocks(audit_rows, read(directory/"gazebo_command.json"), run)

    def series(name):
        rows = np.asarray(read(directory/(name+".json")))
        check(np.isfinite(rows).all() and np.all(np.diff(rows[:, 0]) >= 0.), name)
        return rows

    cmd, odom, world = map(series, ("command", "odom", "world"))
    for kind, rows in (("raw", series("raw_command")), ("smooth", series("smooth")), ("final", cmd)):
        recorded = [[r["sim_ns"]/1e9, *r["value"]] for r in timeline if r["kind"] == kind]
        check(np.allclose(rows, recorded, atol=1e-9, rtol=0) and not np.any(rows[-1, 1:]), kind)
    check(not series("feedback")[:, 2].any(), "unexpected recovery")
    end, stop = original.previous.terminal(cmd, odom, world, events, cancel=False)
    approach = final_approach(cmd, odom, world)
    check(abs(stop["zero_sim_s"]-approach["zero_s"]) < 1e-5, "inconsistent stop time")
    check(np.allclose(original.room.START, world[0, 1:4], atol=1e-8, rtol=0.), "different start")
    plans = read(directory/"plans.json")
    check(len(plans) > 1 and np.all(np.diff([p["stamp"] for p in plans]) > 0)
          and all(len(p["poses"]) >= 2 and math.dist(p["poses"][-1][:2], target[:2]) < 1e-6
                  and abs(math.remainder(p["poses"][-1][2]-math.radians(target[2]), math.tau)) < 1e-6
                  for p in plans), "planner did not reach the requested pose")
    plan_gap = min(original.room.distance(p["poses"]) for p in plans)-original.room.RADIUS
    world_gap = original.room.distance(world[:, 1:3])-radius
    check(min(plan_gap, world_gap) > 0., "blocked grid cell")
    elapsed = events["result"]-events["send"]
    # Last odometry stamp at or before result. This is a reconstructed estimate.
    j = np.searchsorted(rel, elapsed, side="right")-1
    check(j >= 0 and elapsed-rel[j] < .1, "missing result-time sample")
    tol = run["tolerances"]
    # TF estimates and simulator truth at the same odometry stamps.
    xy_error = np.linalg.norm(truth[:, :2]-est[:, :2], axis=1)
    progress = np.r_[0., np.linalg.norm(np.diff(truth[:, :2], axis=0), axis=1).cumsum()]
    checkpoints = []
    for mm in (0, 100, 200, 300, 400, 500):
        k = np.searchsorted(progress, mm/1000)
        if k < len(rel):
            checkpoints.append([mm, round(float(rel[k]), 4), round(float(xy_error[k])*1000, 3)])
    summary = dict(goal_xy_deg=target, plans=len(plans), scans=len(scans), status=run["status"],
                   duration_s=round(elapsed, 4), plan_gap_mm=round(plan_gap*1000, 3),
                   sim_gap_mm=round(world_gap*1000, 3),
                   distance_mm=round(float(np.linalg.norm(np.diff(world[:, 1:3], axis=0), axis=1).sum())*1000, 3),
                   world_xyyaw=end.tolist(), world=pose_error(end, target, tol),
                   estimate_xyyaw=est[-1].tolist(), estimate=pose_error(est[-1], target, tol),
                   result_sample_age_ms=round(float(elapsed-rel[j])*1000, 3),
                   estimate_at_result=pose_error(est[j], target, tol),
                   world_at_result=pose_error(truth[j], target, tol),
                   at_distance_mm_time_s_gap_mm=checkpoints,
                   position_difference_mm=round(float(xy_error[-1])*1000, 4),
                   stop=stop, approach=approach, clocks=timings)
    if details:
        # Scoring remains fixed across both experiments. Do not use rounded mm.
        summary["common_50mm"] = pose_error(end, target, [.05, .12])["within"]
        summary["xy_mm"] = xy_mm
        # Sample the vicinity of result to distinguish pose updates from motion.
        summary["result_offsets_ms_estimate_mm_world_mm"] = [
            [round(float(rel[k]-elapsed)*1000, 3),
             pose_error(est[k], target, tol)["mm"], pose_error(truth[k], target, tol)["mm"]]
            for k in np.flatnonzero((rel >= elapsed-.1) & (rel <= elapsed+.25))]
    return summary


def compare(root):
    if not __debug__:
        raise RuntimeError("Archived checks require assertions")
    radius = original.setup()
    baseline = original.read(BASELINE/"run.json")
    check(original.audit(BASELINE, radius) == original.read(BASELINE.parent/"motion.json"),
          "baseline audit mismatch")
    rows = {"89": analyze(BASELINE, baseline["goal_xy_deg"], radius, baseline)}
    target = goal()
    for i in range(1, 4):
        rows[str(i)] = analyze(root/f"run{i}", target, radius, baseline)
    return rows


def render(root, results):
    """Embed reduced coordinates and the two last-second velocity traces for offline use."""
    data = {}
    for key, row in results.items():
        directory = BASELINE if key == "89" else root/f"run{key}"
        zero = row["approach"]["zero_s"]

        def velocity(name, index):
            return [[round(t-zero, 4), round(v[index-1]*1000, 3)]
                    for t, *v in original.read(directory/(name+".json")) if -1.6 < t-zero <= .3]

        world = np.array(original.read(directory/"world.json"))[:, 1:3]
        plan = np.array(original.read(directory/"plans.json")[0]["poses"])[:, :2]
        points = np.r_[0, np.flatnonzero(np.linalg.norm(np.diff(world, axis=0), axis=1) > 1e-7)+1,
                       len(world)-1]
        data[key] = dict(info=row, path=world[points].round(6).tolist(), plan=plan.round(6).tolist(),
                         cmd=velocity("command", 1), odom=velocity("odom", 4))
    template = Path(__file__).with_name("goal60.html.in").read_text()
    return template.replace("__RUNS__", json.dumps(data, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Directory containing run1, run2 and run3")
    parser.add_argument("--html", type=Path, help="Also write a standalone comparison")
    args = parser.parse_args()
    results = compare(args.root)
    if args.html:
        args.html.write_text(render(args.root, results))
    print(json.dumps(results, indent=2, allow_nan=False))
