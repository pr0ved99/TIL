"""Offline audit of two same-PC WS readers and the actual C1/EKF output. No network."""
from datetime import datetime, timezone, timedelta
import gzip
import json
from pathlib import Path
import re
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"2026-12-14_sensor_link_18"))
from analyze import bag, stamp, pose_series, when, clouds, fit, distances, rotation
import math
from audit_pair import audit
from wifi_motion import Motion,pc_time_ns


def kst(t):
    return datetime.fromtimestamp(float(t),timezone(timedelta(hours=9))).isoformat(timespec="milliseconds")


def data(filename):
    with gzip.open(filename) as inp:
        return [r for r in map(json.loads,inp) if "status" in r]


def gaps(ts):
    dt=np.diff(ts)*1000
    assert min(dt)>0
    return dict(n=len(ts),span_s=round(float(ts[-1]-ts[0]),3),
                hz=round(float(1000/np.mean(dt)),3),max_ms=round(float(max(dt)),3),
                p95_ms=round(float(np.percentile(dt,95)),3))


def communication(run,ui):
    direct=data(run/"direct.ndjson.gz")
    combined=data(run/"status.ndjson.gz")
    pairs=audit(direct,ui,combined)
    assert pairs["identical_pairs"] == len(direct) == len(combined)
    assert not any(pairs[k] for k in ("only_direct", "only_browser", "missing_in_combined"))
    assert all(pairs[k]["over_limit"] == 0 for k in ("direct", "browser", "combined"))
    ds=[r["status"] for r in direct]
    assert all(s["stm_connected"] and not s["stm_stale"] and s["encoder_valid"]
               and s["gyro"] and s["startup_state"]=="READY" for s in ds)
    assert all(s["state"]=="FAULT" and s["reason"]=="ESTOP_ACTIVE"
               and not any(s[k] for k in ("left_pwm","right_pwm","left_cps","right_cps",
                                           "vx_mmps","w_mradps","err","drop")) for s in ds)
    assert len({(s['boot_id'],s['left_count'],s['right_count']) for s in ds})==1
    by_id={(r['status']['boot_id'],r['status']['uptime_ms']):r for r in ui}
    delta=[]
    for row in direct:
        key=tuple(row['status'][k] for k in ('boot_id','uptime_ms'))
        if key in by_id:
            delta.append((by_id[key]['monotonic_ns']-row['monotonic_ns'])/1e6)
    dt=np.diff([r['monotonic_ns'] for r in direct])/1e6
    j=int(np.argmax(dt))
    result=dict(start=kst(when(direct[0])),end=kst(when(direct[-1])),
                estop_active_pwm_cps_zero=True,counts=[ds[-1]['left_count'],ds[-1]['right_count']],
                errors=ds[-1]['err'],drops=ds[-1]['drop'],pair=pairs,
                duration_s=round((direct[-1]['monotonic_ns']-direct[0]['monotonic_ns'])/1e9,3),
                unique_encoder=len({s['encoder_t_ms'] for s in ds}),
                unique_gyro=len({s['gyro']['rx_ms'] for s in ds}),
                peak_direct_end=kst(when(direct[j+1])),
                tcp_ooo_delta=direct[-1]['tcp_rx']['rcv_ooopack']-direct[0]['tcp_rx']['rcv_ooopack'],
                tcp_max_idle_ms=max(r['tcp_rx']['max_idle_ms'] for r in direct),
                max_glib_ms=round(max(r['capture_timing']['max_loop_gap_ms'] for r in direct),3),
                browser_minus_direct_ms=dict(zip(['min','p50','p95','max'],np.percentile(delta,[0,50,95,100]).round(3).tolist())))
    return result,combined


def shutdown(run, msgs):
    """Order recorded events using the PC wall clock. No assumptions about device clocks."""
    def read_stamp(filename, marker):
        lines = (run / filename).read_text().splitlines()
        rows = [line for line in lines if marker in line]
        assert rows
        sec, frac = re.search(r"\[(\d+)\.(\d{9})\]", rows[-1]).groups()
        return int(sec) * 10**9 + int(frac)

    def header_time(topic):
        t = msgs[topic][-1].header.stamp
        return t.sec * 10**9 + t.nanosec

    stop = json.loads((run.parent / "stop.json").read_text())["stop_request_unix_ns"]
    assert (run / "watch.log").read_text().strip().endswith("STOP time limit")
    assert not (run / "failure.json").exists()
    times = {
        "last_scan_stamp": header_time("/c1_live/scan"),
        "last_scan_log": read_stamp("scan.log", "Published C1 scan "),
        "stop_requested": stop,
        "last_odom_stamp": header_time("/odom"),
        "ekf_shutdown": read_stamp("launch.log", "[ekf_node-2] [INFO]"),
        "mapper_stale": read_stamp("mapping.log", "STOP MAPPING: C1 data stale"),
        "bag_closed": read_stamp("record.log", "Recording stopped"),
    }
    assert all(delta > 0 for delta in np.diff(list(times.values())))
    assert "signal_handler(SIGINT/SIGTERM)" in (run / "launch.log").read_text()
    assert (run / "mapping.log").read_text().count("STOP MAPPING") == 1
    assert times["mapper_stale"] - times["last_scan_stamp"] > 300_000_000
    return {name: round((ts-stop)/1e6, 3) for name, ts in times.items()}


def check_angle(scans, static, pt, poses, moving):
    """Compare the same 3 s windows. Reject a turn estimate with poor scan overlap."""
    first, last = min(moving), max(moving)
    intervals=[(first-4,first-1),(last+1,last+4),(stamp(scans[-1])-3,stamp(scans[-1]))]
    groups=clouds(scans,static,pt,poses,intervals)
    report={}
    for tag,i,j in [('turn',0,1),('after',1,2)]:
        a,_,pose_a=groups[i]
        b,_,pose_b=groups[j]
        transform=fit(a,b)
        corrected=b @ rotation(math.radians(transform["yaw_deg"])).T + transform["xy_m"]
        report[tag]=dict(start_scan_count=len(pose_a),end_scan_count=len(pose_b),
                         ekf_yaw_deg=round(float(np.degrees(pose_b[:,2].mean()-pose_a[:,2].mean())),3),
                         lidar_fit=transform,residual=distances(a,corrected))
    return report


def verify(run):
    result,rows=communication(run,data(run/"browser.ndjson.gz"))
    msgs,static=bag(run)
    result["relative_to_stop_ms"] = shutdown(run, msgs)
    odom,tf=msgs["/odom"],msgs["/tf"]
    pt,poses=pose_series(odom)
    assert len(odom)==len(tf)>0
    for a,b in zip(odom,tf):
        assert a.header==b.header and a.child_frame_id==b.child_frame_id
        p,q=a.pose.pose,b.transform
        assert (p.position.x,p.position.y,p.position.z)==(q.translation.x,q.translation.y,q.translation.z)
        assert p.orientation==q.rotation
    stats={"odom_tf_pairs":len(odom),"output":gaps(pt)}
    model=Motion()
    ctr={topic:0 for topic in ('/wheel/odom','/joint_states','/imu/data')}
    unmatched = {}
    for i,row in enumerate(rows):
        try:
            pending=model.process(row,pc_time_ns(row))
        except ValueError as exc:
            stats['replay_stop']=dict(index=i,reason=str(exc))
            break
        for topic,m in pending:
            if ctr[topic]<len(msgs[topic]):
                assert m==msgs[topic][ctr[topic]]
            else:
                unmatched.setdefault(topic, kst(when(row)))
            ctr[topic]+=1
    assert not model.failed and "replay_stop" not in stats
    stats["first_extra_input_time"] = unmatched
    stats["max_update_gap_ms"] = model.report()["max_update_gap_ms"]
    stats["recomputed"]=ctr
    stats["recorded_matching_prefix"]={k:len(msgs[k]) for k in ctr}
    assert all(0<len(msgs[k])<=v for k,v in ctr.items())
    stop_ns = json.loads((run.parent/"stop.json").read_text())["stop_request_unix_ns"]
    assert all(datetime.fromisoformat(t).timestamp() > stop_ns/1e9 for t in unmatched.values())
    # Use a separate post-handling interval, without assuming the robot stayed put at startup.
    imu=msgs["/imu/data"]
    moves=[stamp(m) for m in imu if max(abs(m.angular_velocity.x),abs(m.angular_velocity.y),abs(m.angular_velocity.z))>.08]
    if moves:
        t0,t1=min(moves),max(moves)
        before=np.where(pt<t0-.25)[0]
        after=np.where(pt>t1+.5)[0]
        if before.size and after.size:
            start,stop=before[-1],after[0]
            heading=np.rad2deg(poses[:,2])
            stats['manual_motion']=dict(first_fast=kst(t0),last_fast=kst(t1),
                ekf_delta_deg=round(float(heading[stop]-heading[start]),3),
                after_duration_s=round(float(pt[-1]-pt[stop]),3),
                after_delta_deg=round(float(heading[-1]-heading[stop]),3))
    result['ekf']=stats
    scans,labels,mapped=[msgs[k] for k in ("/c1_live/scan","/c1_live/front_range","/c1_map/scan")]
    result["scan_alignment"] = check_angle(scans,static,pt,poses,moves)
    assert len(scans)==len(labels)>0 and all(a.header==b.header for a,b in zip(scans,labels))
    ids=[int(re.search(r'\[#(\d+)\]',m.text)[1]) for m in labels]
    txt=(run/'scan.log').read_text()
    logged=list(map(int,re.findall(r"Published C1 scan (\d+)",txt)))
    assert min(np.diff(ids))>0
    st=np.array(list(map(stamp,scans)))
    mt=np.array(list(map(stamp,mapped)))
    assert np.array_equal(mt,st) and ids==logged==list(range(1,len(scans)+1))
    assert all(a.header==b.header for a,b in zip(scans,mapped))
    grid=json.loads((run/'grid/status.json').read_text())
    assert grid['scans']==grid['forwarded']==len(scans) and grid['pending']==0
    assert grid['maps']==len(msgs['/map']) and grid['poses']==len(odom)
    brackets=np.searchsorted(pt,mt)
    good=(brackets>0)&(brackets<len(pt))
    assert good.all()
    headers=[json.loads(line.split(' tcp=',1)[-1]) for line in txt.splitlines() if ' tcp=' in line]
    result['c1']=dict(raw=gaps(st),mapped=gaps(mt),first=ids[0],last=ids[-1],
                      missing=sorted(set(range(ids[0],ids[-1]+1))-set(ids)),logged_ids_equal=logged==ids,
                      bracketed=int(good.sum()),first_map_offset=int(np.searchsorted(st,mt[0])),
                      http_timeout_count=txt.count("TimeoutError"),http_tcp=headers,
                      map_halt=grid['halt'],map_messages=grid['maps'])
    return result


if __name__=='__main__':
    print(json.dumps(verify(HERE/'run01'),indent=2))
