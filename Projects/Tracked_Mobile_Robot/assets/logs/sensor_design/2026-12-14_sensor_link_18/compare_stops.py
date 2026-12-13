"""Compare two stationary scenes across a shutdown. Never join the two EKF timelines."""
import gzip
import json
import math
import re

import numpy as np
from scipy.optimize import differential_evolution
from scipy.spatial import cKDTree

from analyze import HERE, bag, clouds, distances, pose_series, rotation, stamp, when


def scene(name):
    path = HERE / name
    with gzip.open(path / "status.ndjson.gz", "rt") as src:
        rows = list(map(json.loads, src))
    data, static = bag(path)
    ts, poses = pose_series(data["/odom"])
    scans = data["/c1_live/scan"]
    labels = data["/c1_live/front_range"]
    seq = [int(x) for x in re.findall(r"Published C1 scan (\d+)", (path/"scan.log").read_text())]
    st = np.array([stamp(m) for m in scans])
    assert len(seq) == len(scans) == len(labels) and min(np.diff(seq)) > 0 and min(np.diff(st)) > 0
    assert all(m.header == label.header and label.text.endswith(f"[#{i}]")
               for i, m, label in zip(seq, scans, labels))
    # Three separate one-second groups give a repeatability check within each stop.
    stop = ts[-1] - .5
    intervals = [(stop-3+i, stop-2+i) for i in range(3)]
    fixed = [r["status"] for r in rows if stop-3 <= when(r) < stop]
    assert len(fixed) >= 25 and len({(x["left_count"], x["right_count"]) for x in fixed}) == 1
    assert all(x["state"] == "DISARMED" and x["left_cps"] == x["right_cps"] == 0 for x in fixed)
    pts = clouds(scans, static, ts, poses, intervals)
    use = (stop-3 <= st) & (st < stop)
    front = [float(label.text.split(":")[1].split("m")[0]) for keep, label in zip(use, labels) if keep]
    report = dict(boot=rows[0]["status"]["boot_id"], window_s=[stop-3, stop],
                  scan_numbers=np.array(seq)[use].tolist(), front_median_m=float(np.median(front)))
    if name == "run04":
        ss = [r["status"] for r in rows]
        assert all(x["state"] == "DISARMED" and x["reason"] == "BOOT" and
                   not any(int(x[k]) for k in ("left_count","right_count","left_pwm","right_pwm",
                                                "left_cps","right_cps","vx_mmps","w_mradps","err","drop"))
                   for x in ss)
        assert len(ts) == len(data["/tf"])
        for m, tf in zip(data["/odom"], data["/tf"]):
            p, t = m.pose.pose, tf.transform
            assert m.header == tf.header and m.child_frame_id == tf.child_frame_id
            assert (p.position.x,p.position.y,p.position.z) == (t.translation.x,t.translation.y,t.translation.z)
            assert p.orientation == t.rotation
        at = np.array([r["elapsed_ms"] for r in rows])
        k = int(np.argmax(np.diff(at))) + 1
        assert k == len(rows) - 4
        report.update(topics={key:len(ms) for key, ms in data.items()},
                      n_rows=len(rows), all_disarmed_zero=True, tf_odom_equal=True,
                      frames=[seq[0],seq[-1]], missing=seq[-1]-seq[0]+1-len(seq),
                      bracketed=int(sum((ts[0]<st)&(st<ts[-1]))),
                      peak_scan_ms=round(max(np.diff(st))*1000,3),
                      peak_odom_ms=round(max(np.diff(ts))*1000,3),
                      last_5=dict(arrival_steps_ms=np.diff(at[k-1:]).round(3).tolist(),
                                  esp_steps_ms=np.diff([x["uptime_ms"] for x in ss[k-1:]]).tolist(),
                                  wheel=[x["tel_count"] for x in ss[k-1:]],
                                  gyro=[x["gyro"]["seq"] for x in ss[k-1:]]))
    return [p[0] for p in pts], report


def register(a, b, seed):
    def thin(points):
        return points[np.unique(np.floor(points/.02), axis=0, return_index=True)[1]]
    a, b = thin(a), thin(b)
    ref, mov = cKDTree(a), cKDTree(b)
    def error(z):
        r = rotation(z[2])
        d1 = ref.query(b @ r.T + z[:2])[0]
        d2 = mov.query((a-z[:2]) @ r)[0]
        return (np.minimum(d1, .2).mean() + np.minimum(d2, .2).mean()) / 2
    # A local room comparison with small heading change, without a wheel/gyro seed.
    fit = differential_evolution(error, [(-.65,.65),(-.45,.45),(-.5,.5)], tol=1e-5,
                                 seed=seed, popsize=10, maxiter=100)
    assert fit.success, fit.message
    x,y,theta = fit.x
    return dict(forward_m=round(x,4), left_m=round(y,4), yaw_deg=round(math.degrees(theta),3),
                shift_m=round(math.hypot(x,y),4))


def compare():
    a, first = scene("run03")
    b, second = scene("run04")
    assert first["boot"] != second["boot"]
    u,v = map(np.vstack, (a,b))
    match = register(u,v,18)
    aligned = v @ rotation(math.radians(match["yaw_deg"])).T + (match["forward_m"],match["left_m"])
    result = dict(run03=first, run04=second, interval_between_windows_s=round(
                  second["window_s"][0]-first["window_s"][1],2),
                  local_scan_fit=match, one_second_fits=[register(x,y,i) for i,(x,y) in enumerate(zip(a,b))],
                  raw=distances(u,v), aligned=distances(u,aligned))
    return result


if __name__ == "__main__":
    print(json.dumps(compare(),indent=2))
