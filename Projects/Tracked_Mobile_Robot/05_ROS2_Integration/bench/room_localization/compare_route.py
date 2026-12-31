"""Compare the Gazebo arrival trajectory with earlier ROOM-02 scan poses, offline."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import yaml
from nav2_msgs.action import NavigateToPose
from rclpy.serialization import deserialize_message

from room_data import CASES, HERE, LOG, SEED, Room, initialize, recording, require, transform
from score_room import beyond, load_tf, predictions, stats, worst

sys.path.insert(0, str(LOG/"2026-12-14_sensor_link_26"))
from clearance import closest
sys.path.pop(0)

SOURCE = LOG/"2026-12-17_sensor_link_89/arrive"
TRACES = LOG/"2026-12-31_drive_room"
# Comparison bins only. These are not tolerances for the robot.
NEAR_M = .10
ANGLE_DEG = 15.


def read(path):
    return json.loads(path.read_text())


def verify_map(room, run):
    """Simulated obstacles include unknown cells. LiDAR scoring uses occupied cells only."""
    cells = np.where(room.grid == 254, 0, 100).astype('i1')
    require(run["reference_sha256"] == room.digest
            and run["map_sha256"] == hashlib.sha256(cells.tobytes()).hexdigest(),
            "different reference or cost map")
    cfg = yaml.safe_load((LOG/"2026-12-14_sensor_link_29/new_inputs/cost.yaml").read_text())
    require(cfg["origin"] == [*room.origin, 0.] and cfg["resolution"] == room.step,
            "different grid geometry")


def trajectory(room):
    ros = SOURCE/"ros"
    run = read(ros/"run.json")
    verify_map(room, run)
    require(run["mode"] == "arrive" and run["sim_time"] and run["status"] == 4
            and run["code"] == 0, "not a successful simulation")
    msg = deserialize_message((ros/"goal.cdr").read_bytes(), NavigateToPose.Goal).pose
    p = msg.pose.position
    goal = np.array([p.x, p.y, 0.])
    require(msg.header.frame_id == "map" and msg.pose.orientation.w == 1.
            and np.allclose(goal, run["goal_xy_deg"], atol=1e-9, rtol=0), "unexpected goal")
    world = np.array(read(ros/"world.json"))
    plans = [np.array(row["poses"])[:, :2] for row in read(ros/"plans.json")]
    motion = read(SOURCE/"motion.json")
    require(np.isfinite(world).all() and np.all(np.diff(world[:, 0]) > 0)
            and world[0, 0] < run["events"]["send"] < run["events"]["result"] < world[-1, 0]
            and len(plans) == motion["plans"] and all(len(line) >= 2 and
                np.linalg.norm(line[-1]-goal[:2]) < 1e-6 for line in plans), "incomplete trajectory")
    path = world[:, 1:]
    end_error = float(np.linalg.norm(path[-1, :2]-goal[:2]))
    # Reuse the closed-cell distance and outer radius in the original arrival audit.
    cfg = yaml.safe_load((LOG/"2026-12-14_sensor_link_27/inputs/precise.yaml").read_text())
    footprint = cfg["local_costmap"]["local_costmap"]["ros__parameters"]["footprint"]
    radius = float(np.linalg.norm(json.loads(footprint), axis=1).max())
    centers = room.origin + (np.argwhere(room.grid != 254)[:, ::-1]+.5)*room.step
    gap, _, _, _, center, edge = closest(path[:, :2], centers, room.step)
    require(round(100*end_error, 3) == motion["world_goal_cm"]
            and round(100*(gap-radius), 3) == motion["min_gap_cm"], "arrival audit mismatch")
    info = dict(world_rows=len(world), plans=len(plans), goal=goal.tolist(),
                start=path[0].tolist(), end=path[-1].tolist(), error_cm=motion["world_goal_cm"],
                radius_m=radius, sim_gap_cm=motion["min_gap_cm"],
                gap_at=center.tolist(), blocked_edge=edge.tolist())
    return path, plans, goal, info


def stations(path):
    """One point per cm of travel plus the end. Keep yaw continuous at ±pi."""
    require(path.ndim == 2 and path.shape[1] == 3 and np.isfinite(path).all(), "bad path")
    step = np.linalg.norm(np.diff(path[:, :2], axis=0), axis=1)
    yaw = np.unwrap(path[:, 2])
    require(step.sum() > 0 and np.all(abs(np.diff(yaw)[step == 0]) < 1e-6),
            "stationary trajectory or in-place rotation")
    dist = np.r_[0., step.cumsum()]
    sample = np.r_[np.arange(0., dist[-1]-1e-10, .01), dist[-1]]
    return sample, np.column_stack([np.interp(sample, dist, val) for val in (path[:, 0], path[:, 1], yaw)])


def project(points, path):
    """Nearest point on every segment, including endpoints and repeated samples."""
    require(len(path) >= 2 and len(points) and np.isfinite(points).all()
            and np.isfinite(path).all(), "bad path or observations")
    start, delta = path[:-1, :2], np.diff(path[:, :2], axis=0)
    square = np.sum(delta*delta, axis=1)
    result = []
    for lo in range(0, len(points), 64):
        rel = points[lo:lo+64, None, :2] - start
        frac = np.clip(np.einsum("nki,ki->nk", rel, delta)/np.where(square, square, 1.), 0., 1.)
        ds = np.linalg.norm(rel-frac[:, :, None]*delta, axis=2)
        i = ds.argmin(axis=1)
        row = np.arange(len(i))
        result.append(np.c_[ds[row, i], i, frac[row, i]])
    distance, index, fraction = np.vstack(result).T
    index = index.astype(int)
    foot = start[index]+fraction[:, None]*delta[index]
    return distance, foot


def angle_deg(a, b):
    return np.abs(np.degrees((a-b+np.pi) % (2*np.pi)-np.pi))


def observations(room, case, report, path):
    t, op, clouds, _, sensor = recording(case)
    seed = initialize(room, op[:SEED], clouds[:SEED])[0][1]
    frames, _ = load_tf(TRACES/f"tf{case}.csv", t[SEED:])
    _, poses = predictions(op[SEED:], seed, frames)
    ds = [room.distances(c, p) for c, p in zip(clouds[SEED:], poses)]
    require(report["case"] == case and report["scored"] == len(poses)
            and stats(ds) == report["windows"]["all"]["amcl"], "different recording or replay")
    if case == 19:
        section = report["windows"]["worst16"]
        i = worst(ds)
        require(i+SEED+1 == section["first"] and stats(ds[i:i+16]) == section["amcl"],
                "different weakest window")
    # Table columns are x, y, yaw, case, scan number, wall hits and valid rays.
    counts = np.array([[np.count_nonzero(d <= .10), len(d)] for d in ds])
    table = np.c_[poses, np.full(len(ds), case), np.arange(len(ds))+SEED+1, counts]
    distance, _ = project(poses, path)
    indices = np.flatnonzero(distance <= NEAR_M)
    hit, n = counts[indices].sum(axis=0)
    past = missed = 0
    for i in indices:
        laser = transform(sensor, poses[i])
        pts = transform(clouds[SEED+i], poses[i])
        mask = beyond(laser, pts, room.marks["mirror"]) | beyond(laser, pts, room.marks["barrier"])
        past += int(mask.sum())
        missed += int((ds[i][mask] > .10).sum())
    nearby = dict(case=case, count=len(indices), points=int(n), hits=int(hit),
                  pct=round(float(hit/n*100), 3) if n else None,
                  beyond=past, beyond_misses=missed, closest_cm=round(float(distance.min()*100), 3))
    return table, nearby


def weak_compare(obs, section, path, plans):
    group = obs[(obs[:, 4] >= section["first"]) & (obs[:, 4] <= section["last"])]
    require(len(group) == 16 and group[:, 6].sum() == section["amcl"]["n"], "wrong scan interval")
    dist, foot = project(group, path)
    i = dist.argmin()
    rows = [project(group, line)[0].min() for line in plans]
    return dict(first=section["first"], last=section["last"], pct=section["amcl"]["pct"],
                nearest_scan=int(group[i, 4]), scan_xy=group[i, :2].tolist(),
                route_xy=foot[i].tolist(), distance_m=round(float(dist[i]), 6),
                plan_min_m=round(float(min(rows)), 6), closest_plan=int(np.argmin(rows))+1)


def lookup(pose, obs):
    distances = np.linalg.norm(obs[:, :2]-pose[:2], axis=1)
    angles = angle_deg(obs[:, 2], pose[2])

    def nearest(allowed):
        if not allowed.any():
            return None
        i = np.argmin(np.where(allowed, distances, np.inf))
        x, y, yaw, case, scan, hits, total = obs[i]
        return dict(case=int(case), scan=int(scan), xy_yaw=[x, y, yaw],
                    cm=round(float(distances[i]*100), 3), deg=round(float(angles[i]), 3),
                    near=bool(distances[i] <= NEAR_M), pct=round(float(100*hits/total), 3))

    return dict(pose=pose.tolist(), any=nearest(np.ones(len(obs), dtype=bool)),
                aligned=nearest(angles <= ANGLE_DEG))


def spans(mask):
    """Inclusive indices of contiguous runs. Do not fill gaps between observations."""
    return np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)-[0, 1]


def analyze():
    room = Room()
    path, plans, goal, info = trajectory(room)
    dist, sample = stations(path)
    info.update(length_m=round(float(dist[-1]), 6), stations=len(dist))
    reports = {r["case"]: r for r in read(TRACES/"summary.json")}
    cases, nearby = {}, []
    for c in CASES:
        cases[c], counts = observations(room, c, reports[c], path)
        nearby.append(counts)
    weak = weak_compare(cases[19], reports[19]["windows"]["worst16"], path, plans)
    obs = np.concatenate(list(cases.values()))
    records = [dict(at_cm=round(float(100*s), 3), **lookup(p, obs)) for s, p in zip(dist, sample)]
    coverage = {}
    for kind in ("any", "aligned"):
        flag = np.array([bool(r[kind] and r[kind]["near"]) for r in records])
        coverage[kind] = dict(count=int(flag.sum()), spans_cm=[
            [records[i]["at_cm"], records[j]["at_cm"]] for i, j in spans(flag)])
    # Sensitivity to descriptive matching choices, separate from scan-to-wall agreement.
    sensitivity = []
    for deg in (10, 15, 30):
        best = [np.linalg.norm(obs[angle_deg(obs[:, 2], p[2]) <= deg, :2]-p[:2], axis=1)
                .min(initial=np.inf) for p in sample]
        sensitivity.append(dict(deg=deg, counts={str(cm): int((np.array(best) <= cm/100).sum())
                                                  for cm in (5, 10, 15)}))
    summary = dict(sim=info, worst19=weak, near_m=NEAR_M, angle_deg=ANGLE_DEG,
                   near_scans=nearby, coverage=coverage, sensitivity=sensitivity,
                   start=records[0], stop=records[-1], goal=lookup(goal, obs))
    grid = ["".join({0: "#", 254: ".", 205: "?"}[v] for v in row) for row in room.grid]
    view = dict(summary=summary, origin=room.origin.tolist(), step=room.step, grid=grid,
                marks=room.marks, records=records, world=path[:, :2].round(6).tolist(),
                plans=[p.round(6).tolist() for p in plans],
                track=cases[19][:, :2].round(5).tolist())
    return summary, view


def export(out, summary, view):
    out.mkdir(parents=True, exist_ok=True)
    (out/"summary.json").write_text(json.dumps(summary, allow_nan=False, indent=2)+"\n")
    with (out/"stations.csv").open("w", newline="") as f:
        csvout = csv.writer(f, lineterminator="\n")
        fields = ["case", "scan", "cm", "deg", "near", "pct"]
        csvout.writerow(["location", "at_cm", "x_m", "y_m", "yaw_rad"] +
                        [k+"_"+name for k in ("any", "aligned") for name in fields])
        for r in [*view["records"], summary["goal"]]:
            csvout.writerow(["world" if "at_cm" in r else "goal", r.get("at_cm"), *r["pose"],
                             *[(r[k] or {}).get(name) for k in ("any", "aligned") for name in fields]])
    template = (HERE/"route.html.in").read_text()
    (out/"compare.html").write_text(template.replace("__DATA__", json.dumps(
        view, allow_nan=False, separators=(",", ":"))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    export(parser.parse_args().output, *analyze())
