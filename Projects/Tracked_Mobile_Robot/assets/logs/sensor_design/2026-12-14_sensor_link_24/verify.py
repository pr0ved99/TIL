"""Offline consistency checks for SENSOR-LINK-24. No ROS nodes or network connections."""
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


def check_status():
    with gzip.open(RUN/'status.ndjson.gz') as f:
        rows = [row for row in map(json.loads, f) if 'status' in row]
    s = [row['status'] for row in rows]
    assert all(d['state']=='FAULT' and d['reason']=='ESTOP_ACTIVE'
               and not any(d[k] for k in ('left_pwm','right_pwm','left_cps','right_cps',
                                          'vx_mmps','w_mradps','drop','err')) for d in s)
    assert len({(d['boot_id'],d['left_count'],d['right_count']) for d in s})==1
    assert all(d['stm_connected'] and not d['stm_stale'] and d['encoder_valid']
               and d['source']=='STM_UART' and d['startup_state']=='READY' for d in s)
    http = [json.loads(row)['status'] for row in (RUN/'preflight.jsonl').read_text().splitlines()]
    assert all(d['boot_id']==s[0]['boot_id'] and d['reason']=='ESTOP_ACTIVE' for d in http[-3:])
    return dict(**series(np.array([r['monotonic_ns'] for r in rows])*1e-9),
                estop_active_pwm_cps_zero=True, counts=[s[0]['left_count'],s[0]['right_count']],
                distinct_gyro=len({d['gyro']['rx_ms'] for d in s}),
                distinct_encoder=len({d['encoder_t_ms'] for d in s}),
                tcp_ooo_delta=rows[-1]['tcp_rx']['rcv_ooopack']-rows[0]['tcp_rx']['rcv_ooopack'])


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
    assert len(msgs['/amcl_pose'])==1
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
    assert len(intervals)==1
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
                drift=relative(path), final_16=scores(tail,np.zeros(3)))


if __name__=='__main__':
    metrics=verify()
    target=HERE/'metrics.json'
    if '--write' in sys.argv:
        target.write_text(json.dumps(metrics,indent=2)+'\n')
    else:
        assert json.loads(target.read_text())==metrics
    print(json.dumps(metrics,indent=2))
