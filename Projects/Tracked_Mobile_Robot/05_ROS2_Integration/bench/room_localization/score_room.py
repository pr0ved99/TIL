"""Compare past-only map corrections against fixed initial alignment, offline."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from room_data import CASES, HERE, LOG, SEED, Room, compose, initialize, recording, require, transform
from data import load as archived_clouds  # 2026-12-14_room_02_slip, on room_data's import path


def load_tf(path, stamps):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    require(np.array_equal([int(r["scan_ns"]) for r in rows], stamps), "mismatched scan stamps")
    frames = np.array([[float(r[k]) for k in ("map_odom_x_m", "map_odom_y_m", "map_odom_yaw_rad")]
                       for r in rows])
    fresh = np.array([int(r["update"]) for r in rows])
    require(np.isfinite(frames).all() and np.isin(fresh, (0, 1)).all() and fresh[0] == 1,
            "invalid replay")
    return frames, fresh


def predictions(odom, initial, frames):
    # Before scoring scan i, use correction i-1, never its own or a later correction.
    require(len(odom) == len(frames), "unmatched corrections")
    fixed = np.array([compose(initial, pose) for pose in odom])
    prior = np.vstack((initial, frames[:-1]))
    corrected = np.array([compose(tr, pose) for tr, pose in zip(prior, odom)])
    return fixed, corrected


def beyond(start, ends, segment):
    """Test whether the ray continues at least 10 cm beyond the marked segment."""
    a, b = np.array(segment)
    delta = ends-start
    line = b-a

    def cross(x, y):
        return x[..., 0]*y[..., 1]-x[..., 1]*y[..., 0]

    den = cross(delta, line)
    safe = np.where(abs(den) > 1e-10, den, 1.)
    t = cross(a-start, line)/safe
    u = cross(a-start, delta)/safe
    return ((abs(den) > 1e-10) & (t >= 0) & (u >= 0) & (u <= 1)
            & ((1-t)*np.linalg.norm(delta, axis=1) >= .10))


def stats(ds):
    v = np.concatenate(ds)
    if not len(v):
        return dict(n=0, pct=None, median_cm=None, p90_cm=None)
    return dict(n=len(v), pct=round(float((v <= .10).mean()*100), 3),
                median_cm=round(float(np.median(v)*100), 3),
                p90_cm=round(float(np.percentile(v, 90)*100), 3))


def worst(ds, width=16):
    # Each range endpoint has equal weight, including in the moving window.
    def rolling(counts):
        return np.convolve(counts, np.ones(width), "valid")
    return int(np.argmin(rolling([(d <= .10).sum() for d in ds])/rolling([len(d) for d in ds])))


def windows(case, ds):
    count = len(ds)
    i = worst(ds)
    result = {"all": slice(0, count), "first16": slice(0, 16),
              "worst16": slice(i, i+16), "last16": slice(count-16, count)}
    if case == 25:
        metrics = json.loads((LOG/"2026-12-14_sensor_link_25/metrics.json").read_text())
        require(not metrics["missing"] and metrics["first_seq"] == 1
                and metrics["passed"] == count+SEED, "scan indices changed")
        for action in ("forward", "turn"):
            for phase in ("before", "during", "after"):
                w = metrics["motion"][action][phase]
                result[action+"_"+phase] = slice(w["first"]-SEED-1, w["last"]-SEED)
    return result


def describe(poses):
    return np.round(poses, 6).tolist()


def nearest(poses, ref):
    """Closest predicted centre at a similar heading, with a complete 16-scan window."""
    delta = np.linalg.norm(poses[:, :2]-ref[:2], axis=1)
    angle = np.abs((poses[:, 2]-ref[2]+np.pi) % (2*np.pi)-np.pi)
    keep = angle <= np.deg2rad(15)
    keep[:7] = keep[-8:] = False
    require(keep.any(), "no comparable heading")
    i = int(np.argmin(np.where(keep, delta, np.inf)))
    return i, float(delta[i]), float(np.rad2deg(angle[i]))


def map_source(room, raw, ref):
    # Secondary context only. These scans contributed to the ROOM-02 occupancy grid.
    times, odom, clouds = archived_clouds("room02")
    tf = np.loadtxt(LOG/"2026-12-14_room_02_amcl/review/map_odom.csv", delimiter=",", skiprows=1)
    require(tf.shape == (len(times), 4) and np.max(abs(tf[:, 0]-times)) < 1e-6,
            "unmatched reference stamps")
    _, poses = predictions(odom, tf[0, 1:], tf[:, 1:])
    i, dist, angle = nearest(poses, ref)
    indices = range(i-7, i+9)
    return dict(first=i-6, last=i+9, centre=i+1, ref_pose=describe(ref), pose=describe(poses[i]),
                pose_gap_cm=round(dist*100, 3), heading_gap_deg=round(angle, 3),
                review=stats([room.distances(clouds[j], poses[j]) for j in indices]),
                raw=stats([raw.distances(clouds[j], poses[j]) for j in indices]))


def compare(case, room, raw, path):
    t, op, clouds, gaps, sensor = recording(case)
    candidates = initialize(room, op[:SEED], clouds[:SEED])
    seed = candidates[0][1]
    times = t[SEED:]
    tf, updates = load_tf(path/f"tf{case}.csv", times)
    require(np.max(abs(tf[0]-seed)) < 1e-5, "unexpected starting transform")
    fixed, prior = predictions(op[SEED:], seed, tf)
    pts = clouds[SEED:]
    fixed_d = [room.distances(p, pose) for p, pose in zip(pts, fixed)]
    prior_d = [room.distances(p, pose) for p, pose in zip(pts, prior)]
    raw_d = [raw.distances(p, pose) for p, pose in zip(pts, prior)]
    masks = []
    for p, pose in zip(pts, prior):
        laser = transform(sensor, pose)
        xy = transform(p, pose)
        masks.append(np.array([beyond(laser, xy, room.marks[k]) for k in ("mirror", "barrier")]))
    ranges = windows(case, prior_d)
    sections = {}
    for key, s in ranges.items():
        marked = np.concatenate(masks[s], axis=1)
        other = ~marked.any(axis=0)
        a, b = np.concatenate(fixed_d[s]), np.concatenate(prior_d[s])
        unedited = np.concatenate(raw_d[s])
        sections[key] = dict(raw=stats([unedited]),
                             raw_only=int(((unedited <= .10) & (b > .10)).sum()),
                             review_only=int(((unedited > .10) & (b <= .10)).sum()),
                             first=s.start+SEED+1, last=s.stop+SEED, frames=s.stop-s.start,
                             fixed=stats([a]), amcl=stats([b]), mirror=int(marked[0].sum()),
                             barrier=int(marked[1].sum()), beyond=stats([b[~other]]),
                             beyond_misses=int((b[~other] > .10).sum()), misses=int((b > .10).sum()),
                             other_fixed=stats([a[other]]), other_amcl=stats([b[other]]))
    info = dict(case=case, scans=len(t), scored=len(pts), updates=int(updates.sum()),
                max_gap_ms=round(float(gaps.max()/1e6), 6), sensor_m=describe(sensor),
                initial=[dict(score=round(score, 6), xy_yaw_rad=describe(p)) for score, p in candidates[:2]],
                seconds=round(float((t[-1]-t[0])/1e9), 3), windows=sections)
    if case == 19:
        info["mapping_reference"] = map_source(room, raw, prior[ranges["worst16"].start+7])
    # Compact offline viewer. Keep full resolution scans in the MCAP files.
    every = {19: 40, 24: 150, 25: 80}[case]
    selected = set(range(0, len(pts), every))
    for key, s in ranges.items():
        selected.update((s.start, (s.start+s.stop-1)//2, s.stop-1))
    shots = []
    track = []
    for i, cloud in enumerate(pts):
        track.append([round(float((times[i]-t[0])/1e9), 3),
                      *np.round(np.r_[fixed[i], prior[i]], 5).tolist(),
                      *[round(float((d[i] <= .10).mean()*100), 2) for d in (fixed_d, prior_d, raw_d)]])
        if i in selected:
            # Exact 10 cm classifications are computed before quantizing for display.
            flags = ((fixed_d[i] <= .10).astype(int) + 2*(prior_d[i] <= .10).astype(int)
                     + 4*masks[i].any(axis=0).astype(int) + 8*(raw_d[i] <= .10).astype(int))
            dots = np.column_stack((np.rint(cloud*1000).astype(int), flags))
            shots.append(dict(i=i, points=dots.tolist()))
    return info, dict(case=case, track=track, shots=shots,
                      jumps={k: (s.start+s.stop-1)//2 for k, s in ranges.items() if k != "all"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replays", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    room, raw = Room(), Room(raw=True)
    stats_by_run = []
    def grid_text(grid):
        return ["".join({0: "#", 254: ".", 205: "?"}[v] for v in row) for row in grid]

    display = dict(origin=room.origin.tolist(), step=room.step, marks=room.marks, first=SEED+1,
                   grid=grid_text(room.grid), raw=grid_text(raw.grid),
                   runs=[])
    for case in CASES:
        info, view = compare(case, room, raw, args.replays)
        stats_by_run.append(info)
        view["windows"] = info["windows"]
        display["runs"].append(view)
    args.out.mkdir(exist_ok=True, parents=True)
    (args.out/"summary.json").write_text(json.dumps(stats_by_run, indent=2, allow_nan=False)+"\n")
    template = (HERE/"room.html.in").read_text()
    data = json.dumps(display, separators=(",", ":"), allow_nan=False)
    (args.out/"compare.html").write_text(template.replace("__DATA__", data))


if __name__ == "__main__":
    main()
