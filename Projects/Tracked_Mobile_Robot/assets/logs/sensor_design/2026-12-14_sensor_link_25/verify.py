"""Offline consistency checks for SENSOR-LINK-25. No ROS nodes or network connections."""
from collections import defaultdict
from pathlib import Path
import gzip
import hashlib
import json
import re
import sys

import numpy as np
import rosbag2_py
import yaml
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

HERE = Path(__file__).resolve().parent
RUN = HERE/'run01'
sys.path.insert(0, str(HERE.parent/'2026-12-14_sensor_link_23'))
from inputs import mount, stamp, yaw, rotation, mask_chassis, as_pose
from seed import scores, digest, candidates, image, origin, cell, unique
from score import compose, relative
from datetime import datetime
from itertools import groupby
from audit_pair import audit


def read_bag():
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(RUN/'bag'), storage_id='mcap'),
                rosbag2_py.ConverterOptions('', ''))
    types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()}
    assert not any('cmd_vel' in name for name in types)
    msgs, fixed = defaultdict(list), {}
    while reader.has_next():
        topic, payload, _ = reader.read_next()
        m = deserialize_message(payload, types[topic])
        if topic == '/tf_static':
            fixed.update({tf.child_frame_id: tf for tf in m.transforms})
        elif topic == '/tf':
            for tf in m.transforms:
                msgs[(tf.header.frame_id, tf.child_frame_id)].append(tf)
        else:
            msgs[topic].append(m)
    return msgs, fixed


def series(ts):
    dt = np.diff(ts)
    assert len(dt) and np.all(dt>0)
    return dict(samples=len(ts), span_s=round(float(sum(dt)),3),
                hz=round(float(1/np.mean(dt)),3), max_ms=round(float(max(dt)*1000),3))


def records(file):
    with gzip.open(RUN/file) as stream:
        return [r for r in map(json.loads,stream) if 'status' in r]


def clock(row):
    return datetime.fromisoformat(row['pc_time']).timestamp()


def check_status():
    direct = records('direct.ndjson.gz')
    ui = records('browser.ndjson.gz')
    combined = records('status.ndjson.gz')
    paired = audit(direct,ui,combined)
    assert not paired['missing_in_combined']
    assert paired['identical_pairs']==len(combined)==len(direct)
    ds = [r['status'] for r in combined]
    assert len(set(d['boot_id'] for d in ds))==1
    assert all(d['stm_connected'] and not d['stm_stale'] and d['encoder_valid']
               and d['source']=='STM_UART' and d['startup_state']=='READY'
               and not (d['err'] or d['drop']) for d in ds)
    names = ('left_pwm','right_pwm','left_cps','right_cps','vx_mmps','w_mradps')
    assert all(not any(d[k] for k in names) and d['state']=='DISARMED' for d in ds[:16]+ds[-16:])
    trace = [(d['state'],d['vx_mmps'],d['w_mradps']) for d in ds]
    compact = [k for k,g in groupby(trace)]
    assert compact == [('DISARMED',0,0),('ARMED',0,0),('ARMED',100,0),('ARMED',0,0),
                       ('DISARMED',0,0),('ARMED',0,0),('ARMED',0,500),('ARMED',0,0),('DISARMED',0,0)]
    phases = [k for k,g in groupby(t['status']['state'] for t in ui)]
    assert phases==['FAULT','DISARMED','ARMED','DISARMED','ARMED','DISARMED','FAULT']
    assert ui[-1]['status']['reason']=='ESTOP_ACTIVE'
    assert sum(b['status']['stm_t_ms']<a['status']['stm_t_ms'] for a,b in zip(ui,ui[1:]))==1
    http = [json.loads(row)['status'] for row in (RUN/'preflight.jsonl').read_text().splitlines()]
    assert all(d['boot_id']==ds[0]['boot_id'] and d['reason']=='ESTOP_ACTIVE' for d in http[-3:])
    periods = []
    for key in [compact[2],compact[6]]:
        i = trace.index(key)
        j = trace.index(('ARMED',0,0),i)
        off = trace.index(('DISARMED',0,0),j)
        stable = next(k for k in range(off,len(ds)-15)
                      if all(not any(d[n] for n in names) for d in ds[k:k+16]))
        periods.append(dict(begin=clock(combined[i]),end=clock(combined[j]),disarm=clock(combined[off]),
                            zero=clock(combined[stable]),rows=j-i,
                            request_s=round(clock(combined[j])-clock(combined[i]),3),
                            left_delta=int(ds[stable]['left_count'])-int(ds[i-1]['left_count']),
                            right_delta=int(ds[stable]['right_count'])-int(ds[i-1]['right_count'])))
    tcp_delta=direct[-1]['tcp_rx']['rcv_ooopack']-direct[0]['tcp_rx']['rcv_ooopack']
    return dict(pair=paired,tcp_ooo_delta=tcp_delta,periods=periods,ui_rows=len(ui),
                begin=combined[0]['pc_time'],end=combined[-1]['pc_time'],exit_estop=True)


def movement(msgs,status,offset,theta,ts,odom,scans,path,front,start):
    # Compare the same scan endpoints in the SLAM map at every sensor timestamp.
    from seed import error
    from analyze import fit
    lo = [t['begin'] for t in status['periods']]
    hi = [t['end'] for t in status['periods']]
    times = ts[start:]
    o = np.stack([np.interp(times,odom[:,0],v) for v in odom[:,1:].T],axis=1)
    clouds = [points(m,offset,theta) for m in scans[start:]]
    dist = [error(c,p) for c,p in zip(clouds,path)]
    def window(index):
        e = np.concatenate([dist[i] for i in index])
        d = [float(re.search(r':([0-9.]+)m',front[start+i].text)[1]) for i in index]
        return dict(first=int(index[0]+start+1),last=int(index[-1]+start+1),scans=len(index),
                    front_median_m=round(float(np.median(d)),3),points=len(e),
                    within_10cm_pct=round(float(np.mean(e<=.1)*100),2),
                    median_cm=round(float(np.median(e)*100),2),
                    p90_cm=round(float(np.percentile(e,90)*100),2))
    def span(a,b):
        return np.flatnonzero((times>=a)&(times<b))
    results={}
    for j,name in enumerate(('forward','turn')):
        before=span(lo[j]-2.2,lo[j]-.2)[-16:]
        after=span(hi[j]+1,hi[j]+3)[:16]
        assert len(before)==len(after)==16
        def displacement(poses):
            a=np.median(poses[before],axis=0)
            b=np.median(poses[after],axis=0)
            dx,dy=rotation(-a[2])@(b[:2]-a[:2])
            return dict(before=as_pose(a),after=as_pose(b),forward_cm=round(float(dx*100),2),
                        left_cm=round(float(dy*100),2),**relative(np.stack([a,b])))
        # Register robot-frame point sets without using map, EKF or AMCL as a seed.
        first, last = [np.vstack([clouds[k] for k in subset]) for subset in (before,after)]
        lidar, reverse = fit(first,last), fit(last,first)
        cycle = np.asarray(lidar['xy_m']) + rotation(np.deg2rad(lidar['yaw_deg'])) @ reverse['xy_m']
        residual = dict(xy_cm=round(float(np.linalg.norm(cycle))*100,3),
                        yaw_deg=round(lidar['yaw_deg']+reverse['yaw_deg'],3))
        # Search on the saved map independently at each stop. Not ground truth.
        searches = [candidates(c)[0] for c in (first,last)]
        alternative = dict(stops=searches,yaw_change=round(searches[1]['pose'][2]-searches[0]['pose'][2],3))
        fused, local = displacement(path), displacement(o)
        results[name]=dict(lidar=lidar,reverse=reverse,cycle=residual,map_search=alternative,
                           before=window(before),during=window(span(lo[j],hi[j])),after=window(after),
                           map=fused,ekf=local,correction_deg=round(fused['turn_deg']-local['turn_deg'],3),
                           lidar_minus_ekf_deg=round(lidar['yaw_deg']-local['turn_deg'],3),
                           lidar_minus_map_deg=round(lidar['yaw_deg']-fused['turn_deg'],3))
    return results


def pose(m):
    p = m.pose.pose
    return stamp(m), p.position.x, p.position.y, yaw(p.orientation)


def tf_row(t):
    tr = t.transform
    return stamp(t), tr.translation.x, tr.translation.y, yaw(tr.rotation)


def points(m, offset, theta):
    r = np.asarray(m.ranges)
    i = np.flatnonzero(np.isfinite(r) & (r>=.25) & (r<=min(m.range_max,15.)))
    a = m.angle_min + i*m.angle_increment + theta
    return offset + r[i,None] * np.stack([np.cos(a),np.sin(a)],axis=1)


def verify():
    msgs, fixed = read_bag()
    status = check_status()
    assert msgs['/map']
    for m in msgs['/map']:
        assert hashlib.sha256(np.asarray(m.data,dtype='i1').tobytes()).hexdigest()==digest
        assert (m.info.height,m.info.width)==image.shape and abs(m.info.resolution-cell)<1e-6
        p = m.info.origin.position
        assert np.allclose([p.x,p.y],origin,rtol=0,atol=1e-6)
        assert abs(yaw(m.info.origin.orientation))<1e-6

    ekf, tf = msgs['/odom'], msgs['odom','base_footprint']
    assert len(ekf)==len(tf)>1
    for m,t in zip(ekf,tf):
        assert m.header==t.header and m.child_frame_id==t.child_frame_id
        assert m.pose.pose.orientation==t.transform.rotation
        a,b = m.pose.pose.position,t.transform.translation
        assert (a.x,a.y,a.z)==(b.x,b.y,b.z)
    assert len(msgs['/amcl_pose'])>1
    odom = np.array([pose(m) for m in ekf])
    odom[:,3] = np.unwrap(odom[:,3])
    raw = msgs['/c1_live/scan']
    filtered = msgs['/c1_map/scan']
    front = msgs['/c1_live/front_range']
    seq = [int(re.search(r'\[#(\d+)\]',m.text)[1]) for m in front]
    assert len(raw)==len(seq)==len(filtered)
    assert seq==list(range(seq[0],seq[0]+len(seq)))
    assert all(a.header==b.header for a,b in zip(raw,filtered))
    assert [stamp(m) for m in raw]==[stamp(m) for m in front]
    assert all(m.header.frame_id=='c1_live_laser' for m in raw)
    stop = json.loads((RUN/'ended.json').read_text())
    assert stop['requested'] and stop['last_grid']['halt'] is None
    assert stamp(raw[-1])<=stop['time']
    final = json.loads((RUN/'grid/status.json').read_text())
    assert final['scans']==final['forwarded']==len(raw)
    assert final['pending']==0
    if final['halt']:
        assert final['halt']=='C1 data stale'
        when = float(re.search(r'\[(\d+\.\d+)\].*C1 data stale',(RUN/'masked.log').read_text())[1])
        assert when>stop['time']
    offset, theta = mount(fixed)
    by_time = {stamp(m):m for m in raw}
    masked = 0
    for scan in filtered:
        expected = by_time[stamp(scan)]
        masked += mask_chassis(expected,*offset,theta)
        assert np.array_equal(scan.ranges,expected.ranges,equal_nan=True)
    assert masked==final["masked"]
    ts = np.array([stamp(m) for m in filtered])
    assert (odom[0,0]<ts).all() and (ts<odom[-1,0]).all()
    assert len(msgs['/initialpose'])==1
    assert not any(msgs['/initialpose'][0].pose.covariance)
    initial = pose(msgs['/initialpose'][0])
    sent = json.loads((RUN/'sent.json').read_text())
    options = json.loads((RUN/'seeds.json').read_text())
    assert options[0]==sent['seed'] and abs(initial[0]-sent['time'])<1e-6
    # The first scan can precede the mapper writing the laser mounting transform.
    # Find the one contiguous 12-scan interval reproducing ALL logged hypotheses.
    x,y,angle = json.loads((RUN/'grid/status.json').read_text())['mount']
    assert np.allclose([x,y],offset) and abs(np.angle(np.exp(1j*(angle-theta))))<1e-9
    clouds = [points(m,np.array([x,y]),angle) for m in filtered[:sent['scan_count']]]
    intervals = []
    for i in range(len(clouds)-11):
        cloud = np.vstack(clouds[i:i+12])
        if len(unique(cloud,.035))==options[0]['points'] and candidates(cloud)==options:
            intervals.append([seq[i],seq[i+11]])
    assert len(intervals)==1 and sent["seed_indices"]==list(range(intervals[0][0],intervals[0][1]+1))
    assert options[0]['pose']==as_pose(initial[1:])

    params = yaml.safe_load((HERE/'localization.yaml').read_text())['amcl']['ros__parameters']
    transforms = np.array([tf_row(m) for m in msgs['map','odom']])
    transforms[:,0] -= params['transform_tolerance']
    estimates = np.array([pose(m) for m in msgs['/amcl_pose']])
    # Count every transform and scan by the original measurement time.
    start = int(np.argmin(abs(ts-transforms[0,0])))
    assert np.allclose(transforms[:,0],ts[start:],atol=1e-6,rtol=0)
    assert start>=12 and np.all(np.diff(transforms[:,0])>0)
    path = compose(odom,transforms)
    idx = np.abs(estimates[:,0,None]-transforms[:,0]).argmin(axis=1)
    assert np.max(np.abs(estimates[:,0]-transforms[idx,0]))<1e-6
    delta = path[idx]-estimates[:,1:]
    delta[:,2] = np.angle(np.exp(1j*delta[:,2]))
    assert np.max(np.abs(delta))<1e-4
    # These scans also reached AMCL. This reports overlap, not independent truth.
    tail = np.vstack([points(m,offset,theta) @ rotation(p[2]).T+p[:2]
                      for m,p in zip(filtered[-16:],path[-16:])])
    return dict(map_sha256=digest, cells=int(image.size), status=status,
                odom_and_tf=series(odom[:,0]), scan=series([stamp(m) for m in raw]),
                first_seq=seq[0], last_seq=seq[-1], missing=seq[-1]-seq[0]+1-len(seq),
                passed=len(filtered), masked=masked, initialization_scans=start,
                seed_seq=intervals[0], first_candidates=options[:2], initial=as_pose(initial[1:]),
                map_tf=series(transforms[:,0]), estimates=len(estimates),
                max_pose_tf_difference=round(float(np.abs(delta).max()),8),
                start_pose=as_pose(path[0]), end_pose=as_pose(path[-1]),
                motion=movement(msgs,status,offset,theta,ts,odom,filtered,path,front,start), final_16=scores(tail,np.zeros(3)))


if __name__=='__main__':
    metrics=verify()
    target=HERE/'metrics.json'
    if '--write' in sys.argv:
        target.write_text(json.dumps(metrics,indent=2)+'\n')
    else:
        assert json.loads(target.read_text())==metrics
    print(json.dumps(metrics,indent=2))
