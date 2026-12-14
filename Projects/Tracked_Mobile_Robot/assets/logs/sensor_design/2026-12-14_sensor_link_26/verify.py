"""Recheck the recorded ROS 2 results and the full swept disk without launching nodes."""
import json
import math
import sys
import numpy as np
from action_msgs.msg import GoalStatus
from nav_msgs.msg import OccupancyGrid
from nav2_msgs.action import ComputePathToPose
from nav2_msgs.msg import Costmap
from rclpy.serialization import deserialize_message
from scene import (HERE, CASES, GRID, OCC, CELL, ORIGIN, RADIUS, BODY_RADIUS, START,
                   FOOTPRINT, W, H, DIGEST, goal, ORIGINAL, SOURCE_DIGEST, BLOCK_ROWS, LIMIT_Y)
from clearance import closest


def read(file):
    return json.loads(file.read_text())


def clearance(path, cells):
    centers = ORIGIN+(cells+.5)*CELL
    d,k,f,i,a,b = closest(path,centers,CELL)
    return dict(center_m=round(d,9),body_margin_cm=round((d-BODY_RADIUS)*100,3),
                planner_margin_mm=round((d-RADIUS)*1000,3),
                cell=cells[i].tolist(),segment=k,fraction=round(f,6),
                center=a.round(8).tolist(),nearest=b.round(8).tolist())


def evaluate(path):
    assert np.all((path>=ORIGIN)&(path<=ORIGIN+CELL*np.array([W,H])))
    occ=clearance(path,np.argwhere(GRID==0)[:,::-1])
    # Pad outside with a cell border. A path inside this rectangle cannot approach
    # the exterior without first encountering the border.
    unseen=clearance(path,np.argwhere(np.pad(GRID,1,constant_values=205)==205)[:,::-1]-1)
    # Distance to the horizontal test boundary is linear on each segment.
    lower=float(path[:,1].min())-LIMIT_Y
    minimum=min(occ['center_m'],unseen['center_m'])
    return dict(occupied=occ,unknown_or_edge=unseen,clear_of_body=minimum>BODY_RADIUS,
                strip_center_m=round(lower,9),strip_planner_margin_mm=round((lower-RADIUS)*1000,3),
                clear_of_planning_disk=minimum>RADIUS,
                length_m=round(float(np.linalg.norm(np.diff(path,axis=0),axis=1).sum()),6))


def audit(folder):
    meta=read(folder/'run.json')
    assert meta['start']==START and meta['grid_sha256']==DIGEST and not meta['use_start']
    assert not any('cmd_vel' in name for name in meta['graph']['topics'])
    assert not {'controller_server','bt_navigator','behavior_server'} & set(meta['graph']['nodes'])
    for filename in ['map.cdr','map_after.cdr']:
        m=deserialize_message((folder/filename).read_bytes(),OccupancyGrid)
        assert m.header.frame_id=='map' and (m.info.width,m.info.height)==(W,H)
        assert np.array_equal(np.array(m.data).reshape(H,W),OCC)
        assert abs(m.info.resolution-CELL)<1e-6
        assert np.allclose([m.info.origin.position.x,m.info.origin.position.y],ORIGIN,atol=1e-6,rtol=0)
    cost=deserialize_message((folder/'costmap.cdr').read_bytes(),Costmap)
    info=cost.metadata
    assert cost.header.frame_id=='map' and (info.size_x,info.size_y)==(W,H)
    assert abs(info.resolution-CELL)<1e-6
    assert np.allclose([info.origin.position.x,info.origin.position.y],ORIGIN,atol=1e-6,rtol=0)
    before=np.array(cost.data,dtype='u1').reshape(H,W)
    assert before.tobytes()==(folder/'costmap.bin').read_bytes()
    sx,sy=np.floor((np.array(START[:2])-ORIGIN)/info.resolution+.5).astype(int)
    assert (before[:BLOCK_ROWS,:]==254).all()
    assert GRID[sy,sx]==254 and before[sy,sx]<253
    allowed=before.copy()
    allowed[sy,sx]=0
    def changes(basename):
        after=np.fromfile(folder/basename,dtype='u1').reshape(H,W)
        assert np.array_equal(after,allowed) or np.array_equal(after,before)
        return [[int(x),int(y),int(before[y,x]),int(after[y,x])] for y,x in np.argwhere(after!=before)]
    result={}
    for name,case in CASES.items():
        entry=read(folder/(name+'.json'))
        response=deserialize_message((folder/(name+'.cdr')).read_bytes(),ComputePathToPose.Result)
        assert response.error_code==entry['error_code'] and response.error_msg==entry['error_msg']
        assert entry['goal']==goal(case) and entry['cell']==case['cell']
        assert entry['changed_costs']==changes(name+'.cost.bin')
        x,y=case['cell']
        poses=response.path.poses
        paths=[]
        for loc in poses:
            q=loc.pose.orientation
            paths.append([loc.pose.position.x,loc.pose.position.y,math.degrees(2*math.atan2(q.z,q.w))])
        assert paths==entry['poses']
        inside=0<=x<W and 0<=y<H
        slot=dict(goal=entry['goal'],cell=[x,y],status=entry['status'],code=entry['error_code'],
                  count=len(poses),cell_value=int(OCC[y,x]) if inside else None,
                  cost_before=int(before[y,x]) if inside else None)
        if case['expect']=='route':
            assert entry['status']==GoalStatus.STATUS_SUCCEEDED and not response.error_code
            assert response.path.header.frame_id=='map' and len(poses)>1
            assert entry['check']==dict(valid=True,invalid=[])
            assert np.allclose(paths[-1],entry['goal'],rtol=0,atol=1e-6)
            path=np.array([START]+paths)[:,:2]
            assert np.linalg.norm(path[0]-path[1])<=CELL/math.sqrt(2)
            route=evaluate(path)
            assert route['strip_planner_margin_mm']>0
            assert route['clear_of_planning_disk'] and route['clear_of_body']
            length=float(np.linalg.norm(np.diff(path[1:],axis=0),axis=1).sum())
            slot.update(route=route,direct=evaluate(path[[0,-1]]),path_m=round(length,6),
                        first_point_offset_m=round(float(np.linalg.norm(path[0]-path[1])),6))
        else:
            assert entry['status']==GoalStatus.STATUS_ABORTED and not poses and not entry['check']
            assert entry['error_code']=={'old':206,'requested':208,'wall':206,'near':208,'unseen':206,'outside':204}[name]
        result[name]=slot
    assert CASES['old']['cell']==[51,13] and ORIGINAL[13,51]==254 and GRID[13,51]==0
    assert result['old']['cost_before']==254 and result['requested']['cost_before']==253
    assert math.isclose(RADIUS,.23) and BLOCK_ROWS==20
    for name,delta in [('requested',[0,.60,0]),('bend',[-.10,.60,0])]:
        assert np.allclose(np.subtract(result[name]['goal'],result['old']['goal']),delta,rtol=0,atol=1e-9)
        xy=result[name]['goal'][:2]
        result[name]['original_goal_clearance']=clearance(np.array([xy,xy]),np.argwhere(ORIGINAL==0)[:,::-1])
    assert result['requested']['original_goal_clearance']['center_m']<RADIUS
    assert result['bend']['original_goal_clearance']['center_m']>RADIUS
    assert result['wall']['cell_value']==100 and result['near']['cell_value']==0
    assert result['unseen']['cell_value']==-1 and result['outside']['cell_value'] is None
    assert result['center']['direct']['clear_of_planning_disk']
    assert not any(result[k]['direct']['clear_of_body'] for k in ['bend','upper'])
    return dict(source_grid_sha256=SOURCE_DIGEST,
                exclusion=dict(surveyed=False,physical_drive_verified=False,blocked_bottom_rows=BLOCK_ROWS,
                               top_y_m=LIMIT_Y,changed_cells=int(np.count_nonzero(GRID!=ORIGINAL))),
                grid_sha256=DIGEST,cell_m=CELL,cells=W*H,footprint=FOOTPRINT.tolist(),
                radius_m=RADIUS,body_radius_m=round(BODY_RADIUS,9),start=START,
                cost_delta_idle=changes('costmap_idle.bin'),cases=result)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run without Python optimization')
    a,b=HERE/'run01',HERE/'run02'
    first=audit(a)
    assert first==audit(b)
    for name in CASES:
        assert read(a/(name+'.json'))==read(b/(name+'.json'))
    target=HERE/'metrics.json'
    if '--write' in sys.argv:
        target.write_text(json.dumps(first,indent=2)+'\n')
    else:
        assert first==read(target)
    print('Two runs verified. Grid change',first['cost_delta_idle'])
    for name,c in first['cases'].items():
        print(name,c['code'],c['count'],c.get('path_m'),c.get('route',{}).get('length_m'))
