"""Recheck the paired runs. No simulator, hardware or ROS graph required."""
import hashlib
import json
import math
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from nav_msgs.msg import OccupancyGrid
from rclpy.serialization import deserialize_message
from room28 import HERE, S27, INPUT, SOURCE_DIGEST, ORIGINAL, ORIGIN, CELL, START
# The older planning stage also has a verify.py. Select the archived *tracking* checks.
sys.path.insert(0,str(S27))
from verify import audit as tracking, map_odom, read, validate_scene, XY, PATH, deviation

NAMES=[f'smooth_{k}{i}' for i in (1,2,3) for k in ('wheel','amcl')]+['smooth_cancel']


def scene():
    outer=validate_scene()[1]
    room=ET.parse(INPUT/'room.sdf')
    prev=ET.parse(S27/'inputs/room.sdf')
    link='.//model[@name="grid_exclusion"]/link'
    def boxes(tree):
        return [(b.findtext('pose'),b.findtext('geometry/box/size')) for b in tree.findall(link+'/collision')]
    assert boxes(room)==boxes(prev)
    # Disallow invented walls from the provisional stripe or from unknown cells.
    seen=np.zeros_like(ORIGINAL)
    for v in room.findall(link+'/visual'):
        pose=np.fromstring(v.findtext('pose'),sep=' ')
        size=np.fromstring(v.findtext('geometry/box/size'),sep=' ')
        coords=(np.array([pose[:2]-size[:2]/2,pose[:2]+size[:2]/2])-ORIGIN)/CELL
        assert np.allclose(coords,np.rint(coords),atol=1e-7,rtol=0)
        (a,b),(c,d)=np.rint(coords).astype(int)
        seen[b:d,a:c]+=1
    assert np.array_equal(seen,ORIGINAL==0)
    sensor=room.find('.//sensor[@type="gpu_lidar"]')
    assert np.allclose(np.fromstring(sensor.findtext('pose'),sep=' '),[.065,0,.095,0,0,0])
    assert sensor.findtext('gz_frame_id')=='laser_frame'
    return outer


def interp(data,t):
    return np.column_stack([np.interp(t,data[:,0],col) for col in data[:,1:4].T])


def compose(offset,local):
    angle=offset[:,2]
    c,s=np.cos(angle),np.sin(angle)
    x,y,theta=local.T
    return offset+np.column_stack((c*x-s*y,s*x+c*y,theta))


def trace(folder):
    run=read(folder/'run.json')
    ev=run['events']
    start,stop=ev['send'],ev['result']
    def rows(k):
        return np.array(read(folder/(k+'.json')),dtype=float)
    world,odom,scans,poses,tf=map(rows,['world','odom','scans','poses','corrections'])
    assert run['localization'] in ('wheel','amcl') and run['tolerances']==[.05,.12]
    assert run['reference_sha256']==SOURCE_DIGEST
    assert scans.shape[1]==361 and np.allclose(run['laser'],[-math.pi,math.pi/180,.1,8.])
    assert scans[0,0]<start and scans[-1,0]>=stop+2.6
    assert np.all((np.diff(scans[:,0])>0)&(np.diff(scans[:,0])<.15))
    assert np.isfinite(scans[:,1:]).sum(axis=1).min()>60
    assert np.nanmin(scans[:,1:])>=.1-1e-6 and np.nanmax(scans[:,1:])<=8.0001
    assert np.nanmax(abs(scans[np.searchsorted(scans[:,0],start),1:]-scans[-1,1:]))>.05
    # Interpolate both ground truth and wheel odometry onto one common time axis.
    t=odom[(odom[:,0]>=start)&(odom[:,0]<=stop+2.6),0]
    truth=interp(world,t)
    wheel=interp(map_odom(odom),t)
    if run['localization']=='amcl':
        assert 'amcl' in run['graph']['nodes']
        m=deserialize_message((folder/'reference.cdr').read_bytes(),OccupancyGrid)
        assert hashlib.sha256(np.asarray(m.data,dtype='i1').tobytes()).hexdigest()==SOURCE_DIGEST
        assert (m.info.height,m.info.width)==ORIGINAL.shape and m.header.frame_id=='map'
        assert np.allclose([m.info.origin.position.x,m.info.origin.position.y,m.info.resolution],[*ORIGIN,CELL])
        assert tf.ndim==2 and tf.shape[1]==5 and len(tf)>1 and np.all(np.diff(tf[:,1])>0)
        assert tf[0,1]<start and tf[-1,1]>=stop+2.6 and np.diff(tf[:,1]).max()<.25
        assert len(poses)>1 and poses[0,0]<start and np.all(np.diff(poses[:,0])>0)
        # Published AMCL poses must correspond to scans. Confirm the 0.2 s tolerance
        # and recompute the update using the odometry at the *scan* timestamp.
        stamps=poses[:,0]
        assert np.max(np.min(abs(stamps[:,None]-scans[:,0]),axis=1))<1e-5
        match=np.abs(stamps[:,None]+.2-tf[:,1]).argmin(axis=1)
        assert np.allclose(tf[match,1],stamps+.2,rtol=0,atol=1e-5)
        assert np.allclose(compose(tf[match,2:],interp(odom,stamps)),poses[:,1:],rtol=0,atol=1e-5)
        # TF lookup at odom time, using stamped transforms, including intermediate updates.
        estimate=compose(interp(tf[:,1:],t),interp(odom,t))
    else:
        assert not len(poses) and not len(tf) and 'amcl' not in run['graph']['nodes']
        estimate=wheel
    return run,t-start,truth,wheel,estimate,scans,poses


def audit(folder,radius):
    record=tracking(folder,radius)
    run,t,truth,wheel,estimate,scans,poses=trace(folder)
    duration=record['duration_s']
    # The inherited 27 summary uses the original map->odom for its wheel estimate.
    record['wheel_xyyaw']=record.pop('estimated_xyyaw')
    record['wheel_error_cm']=record.pop('estimated_error_cm')
    record['wheel_world_delta_cm']=record.pop('odom_world_delta_cm')
    end=estimate[-1]
    assert np.allclose(record['world_xyyaw'],truth[-1],rtol=0,atol=1e-5)
    active=t<=duration
    travel=deviation(truth[active,:2])
    peak=travel.argmax()
    record.update(mean_path_deviation_cm=round(float(travel.mean())*100,3),
                  sampled_peak_time_s=round(float(t[active][peak]),3),
                  sampled_peak_world_xy=truth[active][peak,:2].round(5).tolist())
    discrepancy=np.linalg.norm((estimate-truth)[active,:2],axis=1)
    record.update(localization=run['localization'],scan_count=len(scans),pose_updates=len(poses),
                  effective_scan_hz=round((len(scans)-1)/(scans[-1,0]-scans[0,0]),3),
                  estimated_xyyaw=end.tolist(),estimated_error_cm=round(math.dist(end[:2],XY)*100,3),
                  estimate_world_delta_cm=round(math.dist(end[:2],truth[-1,:2])*100,3),
                  tracking_rmse_cm=round(float(np.sqrt(np.mean(discrepancy**2)))*100,3))
    return record


def compare(where):
    radius=scene()
    out={k:audit(where/k,radius) for k in NAMES}
    for k,r in out.items():
        assert r['status']==(5 if k=='smooth_cancel' else 4)
        assert r['localization']==('wheel' if 'wheel' in k else 'amcl')
        assert r['seed']==(2702 if k=='smooth_cancel' else 2702+int(k[-1]))
        print(k,r['world_error_cm'],r['estimated_error_cm'],r['estimate_world_delta_cm'],
              r['max_path_deviation_cm'],r['tracking_rmse_cm'],r['scan_count'],r['pose_updates'])
    averages={}
    for mode in ['wheel','amcl']:
        group=[r for k,r in out.items() if r['status']==4 and r['localization']==mode]
        assert len(group)==3
        averages[mode]={f:round(float(np.mean([r[f] for r in group])),3) for f in
            ['world_error_cm','world_yaw_error_deg','estimated_error_cm','estimate_world_delta_cm',
             'max_path_deviation_cm','mean_path_deviation_cm','tracking_rmse_cm','duration_s']}
    return dict(means=averages,trials=out)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    result=compare(HERE)
    if '--write' in sys.argv:
        (HERE/'metrics.json').write_text(json.dumps(result,indent=2)+'\n')
    else:
        assert result==read(HERE/'metrics.json')
