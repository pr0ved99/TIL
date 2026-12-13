"""Audit one real drive. Never join the post-timeout records to the last local pose."""
from datetime import datetime, timezone, timedelta
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

from room import HERE, C1
sys.path.insert(0,str(C1))
from analyze import bag, stamp, when, pose_series, yaw, mount
from wifi_motion import Motion, pc_time_ns
from room_mapper import mask_chassis

RUN = HERE/"run02"


def kst(t):
    return datetime.fromtimestamp(t,timezone(timedelta(hours=9))).isoformat(timespec="milliseconds")


def audit():
    with gzip.open(RUN/"status.ndjson.gz") as f:
        rows = list(map(json.loads,f))
    s = [r["status"] for r in rows]
    assert len({m["boot_id"] for m in s})==1 and all(m["err"]==m["drop"]==0 for m in s)
    assert all(m["state"] in ("ARMED","DISARMED") for m in s)
    assert s[-1]["state"]=="DISARMED" and not any(s[-1][k] for k in ("left_pwm","right_pwm","left_cps","right_cps"))
    t = np.array([when(r) for r in rows])
    mi = np.diff([r["monotonic_ns"] for r in rows])/1e6
    j, = np.flatnonzero(mi>250)
    j = int(j)
    assert j+7 < len(rows)
    active = [i for i,m in enumerate(s) if m["state"]=="ARMED"]
    first,off = active[0],active[-1]+1
    assert len(active)==off-first and off<j
    assert all(m["left_pwm"]==m["right_pwm"]==0 for m in s[off:])
    data,static=bag(RUN)
    by_time,transforms = data["/odom"],data["/tf"]
    pt,pp = pose_series(by_time)
    assert len(by_time)==len(transforms)
    for a,b in zip(by_time,transforms):
        assert a.header==b.header and a.child_frame_id==b.child_frame_id
        p,q=a.pose.pose,b.transform
        assert (p.position.x,p.position.y,p.position.z)==(q.translation.x,q.translation.y,q.translation.z)
        assert p.orientation==q.rotation
    model=Motion()
    count = {topic:0 for topic in ("/wheel/odom","/imu/data","/joint_states")}
    for i,r in enumerate(rows):
        try:
            pending = model.process(r,pc_time_ns(r))
        except ValueError as exc:
            assert i==j+1
            reason=str(exc)
            break
        for topic,m in pending:
            assert m==data[topic][count[topic]]
            count[topic]+=1
    assert all(n==len(data[k]) for k,n in count.items())
    assert pt[0]<t[first]<t[off]<pt[-1]<t[j+1]
    scans,labels,filtered=[data[k] for k in ("/c1_live/scan","/c1_live/front_range","/c1_map/scan")]
    assert len(scans)==len(labels) and all(a.header==b.header for a,b in zip(scans,labels))
    ids=np.array([int(re.search(r"\[#(\d+)\]",m.text)[1]) for m in labels])
    scan_log=(RUN/"scan.log").read_text()
    emitted=list(map(int,re.findall(r"Published C1 scan (\d+)",scan_log)))
    assert list(ids)==emitted and min(np.diff(ids))>0
    st=np.array([stamp(m) for m in scans])
    mt=np.array([stamp(m) for m in filtered])
    begin,end=np.searchsorted(st,mt[0]),np.searchsorted(st,mt[-1])+1
    assert np.array_equal(mt,st[begin:end]) and pt[0]<mt[0]<t[first]<t[off]<mt[-1]<pt[-1]
    offset,angle=mount(static)
    masked=0
    for original,m in zip(scans[begin:end],filtered):
        masked+=mask_chassis(original,*offset,angle)
        assert original.header==m.header
        assert np.array_equal(original.ranges,m.ranges,equal_nan=True)
    status=json.loads((RUN/"grid/status.json").read_text())
    assert masked==status["masked"] and len(filtered)==status["forwarded"]
    restored=json.loads((RUN/"reload.json").read_text())
    grids=data["/map"]
    assert restored["grid_sha256"]==hashlib.sha256(np.asarray(grids[-1].data,dtype="i1").tobytes()).hexdigest()
    pose_stamps=set(mt)
    poses=data["/pose"]
    assert all(stamp(m) in pose_stamps for m in poses)
    pose=np.array([(stamp(m),m.pose.pose.position.x,m.pose.pose.position.y,
                    math.degrees(yaw(m.pose.pose.orientation))) for m in poses])
    np.savetxt(RUN/"poses.csv",pose,fmt=["%.6f","%.5f","%.5f","%.3f"],delimiter=",",
               header="scan_s,x_m,y_m,yaw_deg",comments="")
    moving=(st>=t[first])&(st<t[off])
    timing=rows[j+1]["capture_timing"]
    retries=[(float(t0),float(ms)) for t0,ms in re.findall(
        r"\[WARN\] \[([0-9.]+)\].*phase=headers phase_ms=([0-9.]+)",scan_log)]
    missing=[int(x) for a,b in zip(ids[:-1],ids[1:]) for x in range(a+1,b)]
    assert retries
    return dict(raw_rows=len(rows),boot_continuous=True,topics={k:len(ms) for k,ms in data.items()},
        start=kst(t[first]),disarm=kst(t[off]),armed_seconds=round(t[off]-t[first],3),
        odom_tf_pairs=len(pt),odom_max_ms=round(max(np.diff(pt))*1e3,3),
        ekf_hz=round((len(pt)-1)/(pt[-1]-pt[0]),3),raw_inputs_match=count,
        ekf_polyline_m=round(np.linalg.norm(np.diff(pp[:,:2],axis=0),axis=1).sum(),3),
        mapping=dict(first_raw_id=int(ids[0]),last_raw_id=int(ids[-1]),logged_ids_match=True,
            before_map_input=int(begin),first_id=int(ids[begin]),last_id=int(ids[end-1]),
            after_map_input=int(len(scans)-end),count=len(mt),masked=masked,bracketed=True,
            peak_gap_ms=round(max(np.diff(mt))*1e3,3),scans_while_armed=int(moving.sum()),
            missing_ids=missing,missing_while_armed=int(sum(np.diff(ids[moving])-1)),
            header_retries=[dict(kst=kst(tt),wait_ms=ms) for tt,ms in retries],
            polyline_m=round(np.linalg.norm(np.diff(pose[:,1:3],axis=0),axis=1).sum(),3),
            last_map_pose=kst(pose[-1,0]),last_map_scan=kst(mt[-1]),
            reloaded=restored),
        gap=dict(start=kst(t[j]),end=kst(t[j+1]),after_disarm_s=round(t[j]-t[off],3),
            duration_ms=round(mi[j],3),state_before=s[j]["state"],state_after=s[j+1]["state"],
            ros_stop=reason,glib=timing,tcp_before=rows[j]["tcp_rx"],tcp_after=rows[j+1]["tcp_rx"],
            next_7_esp_steps_ms=np.diff([m["uptime_ms"] for m in s[j:j+8]]).tolist(),
            burst_7_ms=round(sum(mi[j+1:j+7]),3),raw_rows_after_gap=len(rows)-j-1,
            scans_after_last_pose=int(sum(st>pt[-1])),last_odom=kst(pt[-1]),
            late_marker_count=int(sum((st>t[j])&(st<t[j+1])))))


if __name__=="__main__":
    print(json.dumps(audit(),indent=2))
