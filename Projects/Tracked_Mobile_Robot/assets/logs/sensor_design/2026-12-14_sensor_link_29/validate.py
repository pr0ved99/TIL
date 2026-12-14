"""Recompute NavigateToPose evidence on disk. No nodes, publisher, or simulator."""
from pathlib import Path
import hashlib
import json
import math
import sys
import xml.etree.ElementTree as ET
import numpy as np
from nav2_msgs.action import NavigateToPose
from nav2_msgs.msg import Costmap
from rclpy.serialization import deserialize_message

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'2026-12-14_sensor_link_28'))
from audit28 import trace,scene,read,XY
from verify import GRID,ORIGIN,CELL,BLOCK_ROWS,CMD,DIGEST,START,STOP,RULE,LIMIT_Y,deviation
from clearance import closest

ORIGINAL_DIGEST=DIGEST
NAMES=('pilot','arrive1','arrive2','arrive3','cancel')


def action(folder,run):
    request=deserialize_message((folder/'goal.cdr').read_bytes(),NavigateToPose.Goal)
    result=deserialize_message((folder/'result.cdr').read_bytes(),NavigateToPose.Result)
    assert not request.behavior_tree and request.pose.header.frame_id=='map'
    p=request.pose.pose
    assert np.allclose([p.position.x,p.position.y],XY,rtol=0,atol=1e-8)
    assert p.orientation.w==1 and p.orientation.z==0
    assert result.error_code==run['code']==0 and result.error_msg==run['message']
    assert run['bt_sha256']==hashlib.sha256((HERE/'tree.xml').read_bytes()).hexdigest()
    tree=ET.parse(HERE/'tree.xml')
    assert tree.find('.//ComputePathToPose').get('goal')=='{goal}'
    assert tree.find('.//FollowPath').get('path')=='{path}'
    graph=run['graph']
    assert {'planner_server','bt_navigator','amcl','controller_server','velocity_smoother'}<=set(graph['nodes'])
    assert run['sim_time'] and run['command']==CMD and run['map_sha256']==DIGEST
    assert graph['publishers']==['velocity_smoother'] and graph['subscribers']==['tmr27_bridge','tmr27_trial']
    assert all('cmd_vel' not in name for name in graph['topics'])
    for phase in ('before','after'):
        cost=deserialize_message((folder/(phase+'.cdr')).read_bytes(),Costmap)
        m=cost.metadata
        assert cost.header.frame_id=='map' and GRID.shape==(m.size_y,m.size_x)
        assert np.allclose([m.origin.position.x,m.origin.position.y,m.resolution],[*ORIGIN,CELL],atol=1e-6)
        values=np.asarray(cost.data).reshape(GRID.shape)
        assert (values[GRID==0]==254).all() and (values[:BLOCK_ROWS]==254).all()


def terminal(cmd,odom,world,events,cancel):
    start,end=events['send'],events['result']
    assert start<=events['accepted']<end
    assert cmd.shape[1]==7 and not cmd[:,2:6].any()
    assert start-.02<=cmd[0,0]<=start+.2 and np.diff(cmd[:,0]).max()<.12
    assert np.max(abs(cmd[:,1]))<=.100001 and np.max(abs(cmd[:,6]))<=.390001
    moving=np.flatnonzero(np.max(np.abs(cmd[:,1:]),axis=1)>STOP['max_abs_component'])
    assert len(moving) and moving[-1]<len(cmd)-1 and not cmd[moving[-1]+1:,1:].any()
    zero=cmd[moving[-1]+1,0]
    assert abs(zero-end)<.15
    a=end+STOP['settle_delay_sim_s']
    b=a+STOP['observed_sim_s']
    assert events['observed']>=b
    for samples in (odom,world):
        assert samples[0,0]<=start and samples[-1,0]>=b and np.diff(samples[:,0]).max()<.10
    fixed=odom[(odom[:,0]>=a)&(odom[:,0]<=b)]
    truth=world[(world[:,0]>=a)&(world[:,0]<=b)]
    assert len(fixed)>50 and len(truth)>50 and np.max(abs(fixed[:,4:]))<=STOP['max_abs_component']
    drift=float(np.max(np.linalg.norm(truth[:,1:3]-truth[0,1:3],axis=1)))
    assert drift<.001 and np.ptp(truth[:,3])<.001
    extra={}
    if cancel:
        c=events['cancel']
        assert c>=start+2-1e-7 and c<=events['ack']<=end and zero>=c
        # Score two separate conditions. Preserve the stricter no-nonzero
        # after request result even if the final stop observation succeeds.
        before=cmd[cmd[:,0]<=c][-1]
        assert c-.12<before[0]<=c and before[1]>.03
        post=cmd[moving][cmd[moving,0]>c]
        assert not len(post) or post[-1,0]<=end
        mask=(odom[:,0]>=start)&(odom[:,0]<=b)
        last=np.flatnonzero(mask&(np.max(abs(odom[:,4:]),axis=1)>STOP['max_abs_component']))[-1]
        still=odom[last+1,0]
        assert still>=c
        extra=dict(no_post_request_motion_command=not len(post),
                   post_request_command_ms=np.round((post[:,0]-c)*1000,3).tolist(),
                   post_request_vx=post[:,1].tolist(),cancel_to_zero_ms=round((zero-c)*1000,3),cancel_to_still_sample_ms=round((still-c)*1000,3))
    return truth[-1,1:],dict(zero_sim_s=round(zero,4),drift_mm=round(drift*1000,5),
             stop_samples=len(fixed),peak_mps=round(float(abs(cmd[:,1]).max()),7),
             peak_radps=round(float(abs(cmd[:,6]).max()),7),**extra)


def audit(folder,radius):
    run,t,truth,_,estimate,scans,poses=trace(folder)
    action(folder,run)
    cancel=run['mode']=='cancel'
    assert run['status']==(5 if cancel else 4)
    if cancel:
        assert run['cancel_matched'] and run['cancel_ack']==0
    ev=run['events']
    start,end=ev['send'],ev['result']
    plans=read(folder/'plans.json')
    assert len(plans)>=2 and np.all(np.diff([p['stamp'] for p in plans])>0)
    assert start-.02<=plans[0]['at']<end and plans[-1]['at']<=end+.02
    for path in plans:
        assert path['poses'] and np.isfinite(path['poses']).all()
        assert math.dist(path['poses'][-1][:2],XY)<1e-5
    raw,cmd,odom,world,feedback=(np.array(read(folder/(k+'.json'))) for k in
                                ('raw_command','command','odom','world','feedback'))
    for series in (raw,cmd,odom,world,feedback):
        assert len(series)>10 and np.isfinite(series).all() and (np.diff(series[:,0])>=0).all()
    assert not raw[-1,1:].any() and not feedback[:,2].any()
    final,stats=terminal(cmd,odom,world,ev,cancel)
    dist=math.dist(final[:2],XY)
    if cancel:
        assert dist>.5 and math.dist(final[:2],START[:2])>.05
    else:
        assert dist<RULE['max_final_world_xy_m'] and abs(math.degrees(final[2]))<RULE['max_final_world_yaw_deg']
    centers=ORIGIN+(np.argwhere(GRID!=254)[:,::-1]+.5)*CELL
    pos=world[(world[:,0]>=start)&(world[:,0]<=ev['observed']),1:3]
    gap=closest(pos,centers,CELL)[0]-radius
    assert gap>0 and pos[:,1].min()-LIMIT_Y>radius
    # Same fixed polyline and sampling interval as run 28, independent of replans.
    samples=world[(world[:,0]>=start)&(world[:,0]<=end+STOP['settle_delay_sim_s']+STOP['observed_sim_s']),1:3]
    if run['map_sha256']==ORIGINAL_DIGEST:
        stats['max_deviation_from_28_cm']=round(float(deviation(samples).max())*100,3)
    return dict(status=run['status'],seed=run['seed'],plans=len(plans),first_points=len(plans[0]['poses']),
                duration_s=round(end-start,3),scans=len(scans),poses=len(poses),
                min_gap_cm=round(float(gap)*100,3),world_goal_cm=round(dist*100,3),
                estimated_goal_cm=round(math.dist(estimate[-1,:2],XY)*100,3),
                yaw_deg=round(abs(math.degrees(final[2])),3),**stats)


if __name__=="__main__":
    assert __debug__
    radius=scene()
    folders=[Path(f) for f in sys.argv[1:]] or [HERE/n for n in NAMES]
    results={folder.name:audit(folder,radius) for folder in folders}
    print(json.dumps(results,indent=2))
