"""Align run08 status, scan labels and EKF poses, then compare the two stops."""
from datetime import datetime, timezone, timedelta
import gzip
import json
import math
import re

import numpy as np

from analyze import HERE, WheelOdometry, bag, clouds, distances, pose_series, stamp, when
from compare_stops import register

RUN = HERE / "run08"


def local(t):
    return datetime.fromtimestamp(t, timezone(timedelta(hours=9))).isoformat(timespec="milliseconds")


def analyze():
    with gzip.open(RUN/"status.ndjson.gz") as f:
        rows = list(map(json.loads, f))
    ss = [r["status"] for r in rows]
    rt = np.array([when(r) for r in rows])
    assert len({s["boot_id"] for s in ss}) == 1 and min(np.diff(rt)) > 0
    assert all(s["vx_mmps"] in (0, 100) and s["w_mradps"] == 0 for s in ss)
    idx = [i for i,s in enumerate(ss) if s["vx_mmps"]]
    start, end = idx[0], idx[-1]+1
    assert idx == list(range(start,end)) and all(ss[i]["state"] == "ARMED" for i in idx)
    t0, t1 = rt[start], rt[end]
    intervals = [(t0-4,t0-1),(t1+1,t1+4)]
    stops = []
    for low,high in intervals:
        region = [s for t,s in zip(rt,ss) if low <= t < high]
        assert len({(s["left_count"],s["right_count"]) for s in region}) == 1
        assert all(s["left_cps"] == s["right_cps"] == s["left_pwm"] == s["right_pwm"] == 0 for s in region)
        stops.append([int(region[0][key]) for key in ("left_count","right_count")])
    ticks = np.subtract(*reversed(stops))
    data, static = bag(RUN)
    ts, ps = pose_series(data["/odom"])
    scans, labels = data["/c1_live/scan"], data["/c1_live/front_range"]
    st = np.array([stamp(m) for m in scans])
    ids = np.array([int(re.search(r"\[#(\d+)\]",m.text)[1]) for m in labels])
    log = (RUN/"scan.log").read_text()
    published = list(map(int,re.findall(r"Published C1 scan (\d+)",log)))
    assert min(np.diff(published)) > 0 and published[-len(ids):] == list(ids)
    assert len(scans) == len(labels) and all(m.header == l.header for m,l in zip(scans,labels))
    assert min(np.diff(st)) > 0 and ts[0] < st[0] < st[-1] < ts[-1]
    front = np.array([float(re.search(r":([0-9.]+)m",m.text)[1]) for m in labels])
    ranges = [float(np.median(front[(lo<=st)&(st<hi)])) for lo,hi in intervals]
    drive = (t0<=st)&(st<t1)
    clip = (t0-5<=st)&(st<=t1+5)
    assert np.all(np.diff(ids[clip]) == 1)
    j, = np.flatnonzero(np.diff(ids)>1)
    timeout, = re.findall(r"\[WARN\] \[([0-9.]+)\].*timed out",log)
    assert st[j] < float(timeout) < st[j+1] < t0-5
    def bracket(t):
        return slice(np.searchsorted(t,st[j])-1,np.searchsorted(t,st[j+1])+1)
    statuses = ss[bracket(rt)]
    assert all(s["state"] == "DISARMED" for s in statuses)
    points = clouds(scans,static,ts,ps,intervals)
    (a,aw,p),(b,bw,q) = points
    x,y,angle = np.median(q,axis=0)-np.median(p,axis=0)
    result = dict(
        command=dict(start_kst=local(t0),zero_kst=local(t1),rows=len(idx),
                     status_span_s=round(t1-t0,3),stm_ms=ss[end]["stm_t_ms"]-ss[start]["stm_t_ms"],
                     actual_key_times_recorded=False),
        scans=dict(published=len(published),before_first_bag_scan=len(published)-len(ids),
                   in_bag=len(ids),during_command=int(sum(drive)),drive_ids=ids[drive][[0,-1]].tolist(),
                   continuous_clip=int(sum(clip)),clip_ids=ids[clip][[0,-1]].tolist(),
                   clip_max_gap_ms=round(max(np.diff(st[clip]))*1000,3)),
        http_gap=dict(timeout_kst=local(float(timeout)),seconds_before_command=round(t0-float(timeout),3),
                      missing=list(range(ids[j]+1,ids[j+1])),span_ms=round(1000*(st[j+1]-st[j]),3),
                      status_inside=len(statuses)-2,all_disarmed=True,
                      max_ws_ms=round(1000*max(np.diff(rt[bracket(rt)])),3),
                      odom_inside=len(ts[bracket(ts)])-2,max_pose_ms=round(1000*max(np.diff(ts[bracket(ts)])),3)),
        stops=dict(scan_counts=[len(p),len(q)],counts=stops,delta=ticks.tolist(),
                   wheel_centre_m=round(ticks.mean()*WheelOdometry().metres_per_count,6),
                   ekf_xy_m=[round(x,5),round(y,5)],ekf_shift_m=round(math.hypot(x,y),5),
                   ekf_yaw_change_deg=round(math.degrees(angle),3),front_median_m=ranges,
                   front_change_m=round(ranges[0]-ranges[1],3),lidar_only=register(a,b,18),
                   body=distances(a,b),odom=distances(aw,bw)))
    return result,points


if __name__ == "__main__":
    print(json.dumps(analyze()[0],indent=2))
