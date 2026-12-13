"""Stationary or forward drive diagnostic. Keep the application callback, GLib and Linux TCP clocks distinct."""
import argparse
import gzip
import json
import re
import sys
from pathlib import Path

import numpy as np

from analyze import bag, HERE, stamp
from wifi_motion import Motion, pc_time_ns


def summary(v):
    return dict(zip(("median","p99","max"), np.round(np.percentile(v,[50,99,100]),3).tolist()))


def audit(folder, forward=False):
    with gzip.open(folder/"status.ndjson.gz") as src:
        rows = list(map(json.loads,src))
    ss = [r["status"] for r in rows]
    tcp = [r["tcp_rx"] for r in rows]
    assert all(tcp) and len(ss)>2
    assert len({s["boot_id"] for s in ss}) == 1
    assert all(s["err"] == s["drop"] == s["w_mradps"] == 0 for s in ss)
    stopped = ("left_pwm","right_pwm","left_cps","right_cps","vx_mmps")
    if forward:
        moving = [i for i,s in enumerate(ss) if s["vx_mmps"]]
        assert moving and moving == list(range(moving[0], moving[-1]+1))
        assert all(s["state"] in ("ARMED","DISARMED") for s in ss)
        assert all(ss[i]["state"] == "ARMED" and ss[i]["vx_mmps"] == 100 for i in moving)
        assert ss[-1]["reason"] == "DISARM"
        assert all(s["state"] == "DISARMED" and not any(s[k] for k in stopped)
                   for s in (ss[0],ss[-1]))
    else:
        assert len({(s["left_count"],s["right_count"]) for s in ss}) == 1
        assert all(s["state"] in ("FAULT","DISARMED") and not any(s[k] for k in stopped) for s in ss)
    elapsed=np.array([r["monotonic_ns"] for r in rows])
    assert min(np.diff(elapsed))>0
    gaps=np.diff(elapsed)/1e6
    ooo=np.diff([t["rcv_ooopack"] for t in tcp])
    data, _=bag(folder)
    scans, poses, tf=data["/c1_live/scan"], data["/odom"], data["/tf"]
    assert len(poses)==len(tf)>1
    for m,t in zip(poses,tf):
        assert m.header==t.header and m.child_frame_id==t.child_frame_id
        assert m.pose.pose.orientation==t.transform.rotation
        a,b=m.pose.pose.position,t.transform.translation
        assert (a.x,a.y,a.z)==(b.x,b.y,b.z)
    times, st = [np.array([stamp(m) for m in stream]) for stream in (poses, scans)]
    assert min(np.diff(times))>0 and min(np.diff(st))>0
    model = Motion()
    counts = {t:0 for t in ("/wheel/odom","/joint_states","/imu/data")}
    failed = None
    for j,r in enumerate(rows):
        try:
            msgs = model.process(r,pc_time_ns(r))
        except ValueError as exc:
            failed=dict(index=j,reason=str(exc),after_gap_rows=len(rows)-j)
            break
        for t,m in msgs:
            if counts[t]<len(data[t]):
                assert data[t][counts[t]]==m,(t,counts[t])
            counts[t]+=1
    assert all(counts[t]>=len(data[t])>0 for t in counts)
    labels=data["/c1_live/front_range"]
    nums=[int(re.search(r'\[#(\d+)\]',m.text)[1]) for m in labels]
    assert len(labels) == len(scans) and all(m.header == l.header for m,l in zip(scans, labels))
    assert min(np.diff(nums))>=1
    def event(i):
        i=int(i)
        return dict(index=i+1,utc=rows[i+1]["pc_time"],callback_ms=round(float(gaps[i]),3),
                    esp_step_ms=ss[i+1]["uptime_ms"]-ss[i]["uptime_ms"],
                    timing=rows[i+1]["capture_timing"],tcp_before=tcp[i],tcp_after=tcp[i+1])
    return dict(rows=len(rows),raw_span_s=round(float(elapsed[-1]-elapsed[0])/1e9,3),
                states=sorted({s["state"]+"/"+s["reason"] for s in ss}),
                stationary_counts_pwm_commands=not forward, raw_callback_ms=summary(gaps),
                glib_gap_ms=summary([r["capture_timing"]["max_loop_gap_ms"] for r in rows[1:]]),
                tcp_ooo_delta=int(ooo.sum()),tcp_data_segments=tcp[-1]["data_segs_in"]-tcp[0]["data_segs_in"],
                tcp_bytes_delta=tcp[-1]["bytes_received"]-tcp[0]["bytes_received"],
                max_gap=event(np.argmax(gaps)),
                events=[event(i) for i in np.flatnonzero((gaps>140)|(ooo>0))],
                receiver_failure=failed, sensor_report=model.report(), recorded_inputs_match_prefix=True,
                bag_counts={t:len(ms) for t,ms in data.items()}, odom_tf_match=True,
                odom_hz=round((len(times)-1)/float(times[-1]-times[0]),3),
                pose_gap_ms=summary(np.diff(times)*1000),
                ekf_rate_errors=(folder/"launch.log").read_text().count("Failed to meet update rate"),
                scan_hz=round((len(st)-1)/float(st[-1]-st[0]),3),
                scan_peak_gap_ms=round(float(max(np.diff(st)))*1000,3),
                missing_scan_numbers=int(sum(np.diff(nums)-1)),scans_with_pose=int(sum((times[0]<st)&(st<times[-1]))),
                end_pose_minus_last_scan_ms=round(float(times[-1]-st[-1])*1000,3))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--forward", action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.folder, args.forward),indent=2))
