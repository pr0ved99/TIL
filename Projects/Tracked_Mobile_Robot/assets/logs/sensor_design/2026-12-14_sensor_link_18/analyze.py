"""Read-only audit of the ground run. Compare the same static scene before and after A."""
from collections import defaultdict
from datetime import datetime
import gzip
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
from scipy.spatial import cKDTree
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

HERE = Path(__file__).resolve().parent
RUN = HERE / "run03"
sys.path.insert(0, str(HERE.parents[3] / "05_ROS2_Integration/bench/encoder_odom"))
from wheel_odom import WheelOdometry


def stamp(msg):
    return msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9


def when(row):
    return datetime.fromisoformat(row["pc_time"]).timestamp()


def yaw(q):
    return math.atan2(2*(q.x*q.y + q.w*q.z), 1-2*(q.y*q.y + q.z*q.z))


def bag(run):
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(run/"bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()}
    msgs, static = defaultdict(list), {}
    while reader.has_next():
        topic, payload, _ = reader.read_next()
        m = deserialize_message(payload, types[topic])
        if topic == "/tf_static":
            static.update({tf.child_frame_id: tf for tf in m.transforms})
        elif topic == "/tf":
            msgs[topic].extend(tf for tf in m.transforms if tf.header.frame_id == "odom"
                               and tf.child_frame_id == "base_footprint")
        else:
            msgs[topic].append(m)
    return msgs, static


def rotation(a):
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])


def mount(static):
    t, a = np.zeros(2), 0
    parent = "base_footprint"
    for child in ["base_link", "laser_frame", "c1_live_laser"]:
        tf = static[child]
        assert tf.header.frame_id == parent
        p = tf.transform.translation
        t += rotation(a) @ [p.x, p.y]
        a += yaw(tf.transform.rotation)
        parent = child
    return t, a


def pose_series(odom):
    t = np.array([stamp(m) for m in odom])
    pose = np.array([(m.pose.pose.position.x, m.pose.pose.position.y,
                      yaw(m.pose.pose.orientation)) for m in odom])
    pose[:,2] = np.unwrap(pose[:,2])
    assert np.all(np.diff(t)>0)
    return t, pose


def distances(a, b):
    d = np.r_[cKDTree(a).query(b)[0], cKDTree(b).query(a)[0]]
    q = np.percentile(d, (50,90))*100
    return dict(median_cm=round(q[0],3), p90_cm=round(q[1],3))


def clouds(scans, static, when_odom, poses, intervals):
    offset, angle = mount(static)
    points = []
    for begin, end in intervals:
        before, after, centre = [], [], []
        for m in scans:
            t = stamp(m)
            if not begin <= t < end:
                continue
            assert m.header.frame_id == "c1_live_laser" and when_odom[0] < t < when_odom[-1]
            ranges = np.asarray(m.ranges)
            bearing = m.angle_min + np.arange(len(ranges))*m.angle_increment
            # Remove the chassis and C1 standoffs from both comparisons.
            valid = np.isfinite(ranges) & (ranges >= .25) & (ranges <= m.range_max)
            xy = np.column_stack((np.cos(bearing[valid]), np.sin(bearing[valid]))) * ranges[valid,None]
            base = xy @ rotation(angle).T + offset
            x,y,a = [np.interp(t, when_odom, p) for p in poses.T]
            world = base @ rotation(a).T + (x,y)
            before.append(base)
            after.append(world)
            centre.append((x,y,a))
        points.append((np.vstack(before), np.vstack(after), np.array(centre)))
    return points


def fit(a, b):
    # Independent scan alignment. Sample each occupied 2 cm cell once. Search
    # every integer heading without an EKF seed, then refine with trimmed ICP.
    def reduce(points):
        return points[np.unique(np.floor(points/.02),axis=0,return_index=True)[1]]
    target, moving = map(reduce,(a,b))
    tree = cKDTree(target)
    def loss(theta):
        d = tree.query(moving @ rotation(theta).T)[0]
        return np.minimum(d,.3).mean()
    angle = min(np.deg2rad(np.arange(-180,180)), key=loss)
    seed = math.degrees(angle)
    xy = np.zeros(2)
    for _ in range(60):
        d, idx = tree.query(moving @ rotation(angle).T + xy)
        ok = d <= min(.2, np.percentile(d,80))
        src, dst = moving[ok], target[idx[ok]]
        assert len(src) >= 40
        u,v = src-src.mean(0), dst-dst.mean(0)
        angle = math.atan2(np.sum(u[:,0]*v[:,1]-u[:,1]*v[:,0]),np.sum(u*v))
        xy = dst.mean(0)-src.mean(0) @ rotation(angle).T
    return dict(seed_deg=round(seed,2), yaw_deg=round(math.degrees(angle),3),
                xy_m=np.round(xy,4).tolist(), kept=int(sum(ok)), total=len(moving))


def analyze():
    with gzip.open(RUN/"status.ndjson.gz","rt") as f:
        rows=list(map(json.loads,f))
    s = [r["status"] for r in rows]
    assert len({x["boot_id"] for x in s}) == 1
    assert all(x["vx_mmps"]==0 and x["w_mradps"] in (0,500) for x in s)
    idx = [i for i,x in enumerate(s) if x["w_mradps"]]
    assert idx==list(range(idx[0],idx[-1]+1))
    start,end = idx[0],idx[-1]+1
    t0,t1 = when(rows[start]), when(rows[end])
    # Keep the previous hand movement and the transient of the rotating scan out.
    intervals = [(t0-4,t0-1),(t1+1,t1+4)]
    for low,high in intervals:
        region=[r['status'] for r in rows if low<=when(r)<high]
        assert len({(x['left_count'],x['right_count']) for x in region}) == 1
        assert all(x['left_cps']==x['right_cps']==0 for x in region)
    data, static = bag(RUN)
    scans, poses, transforms = data["/c1_live/scan"], data["/odom"], data["/tf"]
    ts,ps = pose_series(poses)
    assert len(poses)==len(transforms)
    for m,tf in zip(poses,transforms):
        assert m.header == tf.header and m.child_frame_id == tf.child_frame_id
        assert m.pose.pose.orientation == tf.transform.rotation
        assert (m.pose.pose.position.x,m.pose.pose.position.y)==(tf.transform.translation.x,tf.transform.translation.y)
    seq=[int(x) for x in re.findall(r"Published C1 scan (\d+)",(RUN/"scan.log").read_text())]
    st=np.array([stamp(m) for m in scans])
    assert len(seq)==len(scans) and min(np.diff(seq))>0 and np.all(np.diff(st)>0)
    assert len(data["/c1_live/front_range"])==len(scans)
    for i,m,label in zip(seq,scans,data["/c1_live/front_range"]):
        assert m.header == label.header and label.text.endswith(f"[#{i}]")
    paired = (ts[0]<st)&(st<ts[-1])
    turn = (t0<=st)&(st<t1)
    points = clouds(scans,static,ts,ps,intervals)
    (a,aw,p),(b,bw,q) = points
    base1,base2 = np.median(p,0),np.median(q,0)
    ekf_deg=math.degrees(base2[2]-base1[2])
    match = fit(a,b)
    def ticks(x,y):
        return [int(y[k])-int(x[k]) for k in ('left_count','right_count')]
    drive=ticks(s[start-1],s[-1])
    photo=json.loads((HERE/'after_forward.json').read_text())
    final=[row['response'] for row in photo]
    assert all(x['boot_id']==s[-1]['boot_id'] and x['stm_t_ms']>s[-1]['stm_t_ms'] and
               x['state']=='DISARMED' and x['left_pwm']==x['right_pwm']==0 for x in final)
    assert all(ticks(final[0],x)==[0,0] for x in final)
    fwd=ticks(s[-1],final[0])
    model=WheelOdometry()
    result=dict(status_rows=len(rows), duration_s=round(when(rows[-1])-when(rows[0]),3),
        topics={k:len(ms) for k,ms in data.items()}, odom_tf_match=True,
        odom_hz=round((len(ts)-1)/(ts[-1]-ts[0]),3), peak_odom_gap_ms=round(max(np.diff(ts))*1000,3),
        scans=dict(first=seq[0], last=seq[-1], received=len(seq), missing=seq[-1]-seq[0]+1-len(seq),
                   bracketed=int(sum(paired)), hz=round((len(st)-1)/(st[-1]-st[0]),3),
                   max_gap_ms=round(max(np.diff(st))*1000,3), during_turn=int(sum(turn)),
                   turn_bracketed=int(sum(paired&turn)), missing_during_turn=int(np.diff(seq)[turn[1:]].sum()-turn.sum())),
        turn=dict(tel_seconds=(s[end]["stm_t_ms"]-s[start]["stm_t_ms"])/1000,
                  delta_counts=drive, wheel_geometry_deg=round(math.degrees((drive[1]-drive[0])*model.metres_per_count/model.spacing),3),
                  ekf_deg=round(ekf_deg,3), ekf_shift_m=round(np.linalg.norm(base2[:2]-base1[:2]),4),
                  scan_alignment=match, yaw_difference_deg=round(ekf_deg-match['yaw_deg'],3),
                  scan_counts=[len(p),len(q)],points=[len(a),len(b)],
                  body=distances(a,b), odom=distances(aw,bw)),
        timeout=dict(pc_gyro_gap_ms=round(rows[-2]['elapsed_ms']-rows[-4]['elapsed_ms'],6),
             gyro_seq=[x['gyro']['seq'] for x in s[-4:]], stm_gyro_ms=[x['gyro']['rx_ms'] for x in s[-4:]],
             ws_gap_ms=round(rows[-2]['elapsed_ms']-rows[-3]['elapsed_ms'],3),
             next_ws_ms=round(rows[-1]['elapsed_ms']-rows[-2]['elapsed_ms'],3)),
        unrecorded=dict(snapshot_interval_s=round(when(photo[0])-when(rows[-1]),3),delta_counts=fwd,
                        mean_track_m=round(sum(fwd)/2*model.metres_per_count,5)))
    return result,points


if __name__ == "__main__":
    print(json.dumps(analyze()[0],indent=2))
