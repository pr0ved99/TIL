"""Recalculate the physical-simulator observations without starting ROS or Gazebo."""
from pathlib import Path
import json
import math
import sys
import xml.etree.ElementTree as ET
import numpy as np
import yaml
from nav2_msgs.action import FollowPath,ComputePathToPose
from nav2_msgs.msg import Costmap
from rclpy.serialization import deserialize_message
from prepare import HERE,S26,START,CENTER,CMD,GRID,DIGEST,BLOCK_ROWS,ORIGIN,CELL,RADIUS,PROTOCOL
from scene import LIMIT_Y
from clearance import closest

NAMES=['arrive','arrive02','cancel02','precise01','precise02','smooth_cancel','smooth_arrive','smooth_repeat']
XY=np.array(CENTER['goal'][:2])
PATH=np.array([START]+CENTER['poses'])[:,:2]
RULE=yaml.safe_load(PROTOCOL.read_text())
STOP=RULE['stop']


def read(path):
    return json.loads(path.read_text())


def validate_scene():
    controls=yaml.safe_load((HERE/'inputs/control.yaml').read_text())
    polygon=np.asarray(json.loads(controls['local_costmap']['local_costmap']['ros__parameters']['footprint']))
    inner=closest(polygon[[*range(len(polygon)),0]],[[0,0]],1e-10)[0]
    assert inner>=RADIUS and np.allclose(polygon.mean(axis=0),0)
    assert controls['controller_server']['ros__parameters']['general_goal_checker']['xy_goal_tolerance']==.15
    # Reconstruct the blocked grid from actual Gazebo collision boxes.
    root=ET.parse(HERE/'inputs/room.sdf')
    covered=np.zeros_like(GRID)
    for col in root.findall('.//model[@name="grid_exclusion"]/link/collision'):
        pos=np.fromstring(col.findtext('pose'),sep=' ')
        size=np.fromstring(col.findtext('geometry/box/size'),sep=' ')
        assert pos[2]==size[2]/2 and not pos[3:].any()
        bounds=(np.array([pos[:2]-size[:2]/2,pos[:2]+size[:2]/2])-ORIGIN)/CELL
        assert np.allclose(bounds,bounds.round(),rtol=0,atol=1e-7)
        (x,y),(u,v)=bounds.round().astype(int)
        covered[y:v,x:u]+=1
    assert np.array_equal(covered,GRID!=254)
    precise=yaml.safe_load((HERE/'inputs/precise.yaml').read_text())
    precise['controller_server']['ros__parameters']['general_goal_checker']['xy_goal_tolerance']=.15
    assert precise==controls
    return float(inner),float(np.linalg.norm(polygon,axis=1).max())


def map_odom(odom):
    a=math.radians(START[2])
    c,s=math.cos(a),math.sin(a)
    return np.column_stack((odom[:,0],odom[:,1:3]@np.array([[c,s],[-s,c]])+START[:2],odom[:,3]+a))


def deviation(points):
    v=np.diff(PATH,axis=0)
    delta=points[:,None]-PATH[None,:-1]
    t=np.clip((delta*v).sum(axis=2)/(v*v).sum(axis=1).clip(min=1e-15),0.,1.)
    return np.linalg.norm(delta-v*t[:,:,None],axis=2).min(axis=1)


def audit(folder,radius):
    run=read(folder/'run.json')
    cancel=run['mode']=='cancel'
    assert run['sim_time'] and run['domain']>0 and run['command']==CMD
    assert run['map_sha256']==DIGEST and run['code']==0 and run['status']==(5 if cancel else 4)
    smooth=folder.name.startswith('smooth_')
    assert run['graph']['publishers']==['velocity_smoother' if smooth else 'controller_server']
    assert run['graph']['subscribers']==['tmr27_bridge','tmr27_trial']
    assert not any('cmd_vel' in topic for topic in run['graph']['topics'])
    if cancel:
        assert run['cancel_matched'] and run['cancel_ack']==0
    result=deserialize_message((folder/'result.cdr').read_bytes(),FollowPath.Result)
    assert result.error_code==run['code'] and result.error_msg==run['message']
    baseline=deserialize_message((S26/'run01/center.cdr').read_bytes(),ComputePathToPose.Result).path
    request=deserialize_message((folder/'goal.cdr').read_bytes(),FollowPath.Goal)
    assert request.controller_id=='FollowPath' and request.goal_checker_id=='general_goal_checker'
    assert request.path.header.frame_id=='map' and len(request.path.poses)==len(baseline.poses)==42
    for got,expected in zip(request.path.poses,baseline.poses):
        assert got.header.frame_id=='map' and got.pose==expected.pose
    for name in ['before','after']:
        local=deserialize_message((folder/(name+'.cdr')).read_bytes(),Costmap)
        meta=local.metadata
        assert local.header.frame_id=='map' and (meta.size_y,meta.size_x)==GRID.shape
        assert np.allclose([meta.origin.position.x,meta.origin.position.y,meta.resolution],[*ORIGIN,CELL],atol=1e-6,rtol=0)
        cost=np.array(local.data).reshape(GRID.shape)
        assert (cost[GRID==0]==254).all() and (cost[:BLOCK_ROWS]==254).all()
    tol=run.get('xy_override_m',.15)
    if 'tolerances' in run:
        assert run['tolerances']==[tol,.12]
    ev=run['events']
    s,t=ev['send'],ev['result']
    a=t+STOP['settle_delay_sim_s']
    b=a+STOP['observed_sim_s']
    eps=STOP['max_abs_component']
    assert s<=ev['accepted']<t and ev['observed']>=b
    if cancel:
        assert s+2-1e-8<=ev['cancel']<=ev['ack']<=t
    cmd,odo,world,fb=[np.array(read(folder/(k+'.json'))) for k in ('command','odom','world','feedback')]
    for m in (cmd,odo,world,fb):
        assert np.isfinite(m).all() and len(m)>10 and np.all(np.diff(m[:,0])>=0)
    # Do not infer a stop from silence. Require a terminal zero and continuous telemetry.
    assert s-.02<=cmd[0,0]<=s+.2 and np.diff(cmd[:,0]).max()<.12
    moving=np.flatnonzero(np.max(np.abs(cmd[:,1:]),axis=1)>eps)
    last=moving[-1]
    assert cmd[last,1]>.03 and last+1<len(cmd) and not cmd[last+1:,1:].any()
    zero=cmd[last+1,0]
    assert abs(zero-t)<=.15 and not cmd[:,2:6].any()
    # Direct MPPI trials diagnose limit excursions. Enforce both caps after smoothing.
    raw=np.array(read(folder/'raw_command.json')) if smooth else cmd
    assert not raw[-1,1:].any() and 0<=raw[0,0]-s<.2 and abs(raw[-1,0]-t)<.1
    peak=float(abs(cmd[:,1]).max())
    spin=float(abs(cmd[:,6]).max())
    if smooth:
        assert peak<=.100001 and spin<=.390001
    if cancel:
        assert zero>=ev['cancel'] and ev['cancel']-cmd[last,0]<.12
    for m in (odo,world):
        assert m[0,0]<=s and m[-1,0]>=b and np.max(np.diff(m[:,0]))<.1
    settled=odo[(odo[:,0]>=a)&(odo[:,0]<=b)]
    w=world[(world[:,0]>=a)&(world[:,0]<=b)]
    assert len(settled)>=50 and len(w)>=50
    assert np.abs(settled[:,4:]).max()<=eps
    drift=np.linalg.norm(w[:,1:3]-w[0,1:3],axis=1).max()
    assert drift<.001 and np.ptp(w[:,3])<.001
    last_move=np.flatnonzero((odo[:,0]>=s)&(odo[:,0]<=b)&(np.max(abs(odo[:,4:]),axis=1)>eps))[-1]
    stopped=odo[last_move+1,0]
    pos=world[(world[:,0]>=s)&(world[:,0]<=b),1:3]
    assert math.dist(pos[0],START[:2])<.005
    est=map_odom(settled)[-1,1:]
    truth=w[-1,1:]
    err=np.linalg.norm(truth[:2]-XY)
    yaw=abs(math.degrees(truth[2]))
    if not cancel:
        assert err<RULE['max_final_world_xy_m'] and yaw<RULE['max_final_world_yaw_deg']
    else:
        assert err>.5 and math.dist(pos[0],pos[-1])>.05
    # Every segment between Gazebo observations, including the coast after cancel.
    centers=ORIGIN+(np.argwhere(GRID!=254)[:,::-1]+.5)*CELL
    gap=closest(pos,centers,CELL)[0]
    strip=pos[:,1].min()-LIMIT_Y
    assert gap>radius and strip>radius
    r=dict(raw_peak_mps=round(float(abs(raw[:,1]).max()),7),
           peak_mps=round(peak,7),peak_radps=round(spin,7),
           exceeds_limits=peak>.100001 or spin>.390001,
           seed=run['seed'],status=run['status'],xy_tolerance_cm=round(tol*100),
           duration_s=round(t-s,3),commands=len(cmd),feedback_count=len(fb),
           travel_m=round(float(np.linalg.norm(np.diff(pos,axis=0),axis=1).sum()),5),
           world_xyyaw=truth.tolist(),estimated_xyyaw=est.tolist(),
           world_error_cm=round(err*100,3),world_yaw_error_deg=round(yaw,3),
           estimated_error_cm=round(float(np.linalg.norm(est[:2]-XY))*100,3),
           odom_world_delta_cm=round(math.dist(est[:2],truth[:2])*100,3),
           max_path_deviation_cm=round(float(deviation(pos).max())*100,3),
           min_obstacle_gap_cm=round((gap-radius)*100,3),min_strip_gap_cm=round((strip-radius)*100,3),
           stop_odom_samples=len(settled),stop_world_samples=len(w),
           max_abs_stopped_component=float(np.abs(settled[:,4:]).max()),
           world_drift_mm=round(float(drift)*1000,6),
           zero_s=round(zero-s,3),stopped_s=round(stopped-s,3))
    if cancel:
        r.update(cancel_s=round(ev['cancel']-s,3),cancel_to_zero_ms=round((zero-ev['cancel'])*1e3),
                 cancel_to_still_sample_ms=round((stopped-ev['cancel'])*1e3))
    return r


def verify(base):
    inner,outer=validate_scene()
    results={}
    for name in NAMES:
        r=audit(base/name,outer)
        assert (r['status']==5)==(name in ('cancel02','smooth_cancel'))
        assert r['xy_tolerance_cm']==(5 if name.startswith(('precise','smooth_')) else 15)
        results[name]=r
        print(name,r['status'],r['travel_m'],r['world_error_cm'],r['world_yaw_error_deg'],r['stop_odom_samples'])
    return dict(start=START,goal=CENTER['goal'],radius_min_m=inner,radius_max_m=outer,results=results)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    data=verify(HERE)
    if '--write' in sys.argv:
        (HERE/'metrics.json').write_text(json.dumps(data,indent=2)+'\n')
    else:
        assert data==read(HERE/'metrics.json')
