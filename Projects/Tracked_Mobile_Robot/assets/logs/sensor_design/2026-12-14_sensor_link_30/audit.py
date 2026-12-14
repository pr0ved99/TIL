"""Check recorded actions, output and Gazebo independently of the gate implementation."""
from pathlib import Path
import hashlib
import json
import math
import sys
import numpy as np
from rclpy.serialization import deserialize_message
from nav2_msgs.action import NavigateToPose
from nav2_msgs.msg import Costmap

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / '2026-12-14_sensor_link_29'
sys.path.insert(0, str(OLD))
import validate as previous
import room02 as room
import verify
import audit28
from audit28 import read

GOAL = room.CENTER['goal'][:2]
RUNS = ('first','phase28','phase16','phase04','phase30','phase22','arrival')


def setup():
    room.validate_world()
    verify.START = room.START
    audit28.SOURCE_DIGEST = room.REF_HASH
    audit28.ORIGINAL = room.REF[::-1]
    audit28.ORIGIN, audit28.CELL = room.ORIGIN, room.CELL
    return verify.validate_scene()[1]


def clocks(rows, gz, run):
    # Host monotonic time orders callbacks, including events in a single /clock tick.
    # Only compare DDS write times with system time. Never subtract different clocks.
    def only(kind):
        return [r for r in rows if r['kind']==kind]
    def one(kind):
        row, = only(kind)
        return row
    assert all(a['mono_ns']<b['mono_ns'] and a['sim_ns']<=b['sim_ns'] for a,b in zip(rows,rows[1:]))
    assert max(abs((r['mono_ns']-rows[0]['mono_ns'])-(r['system_ns']-rows[0]['system_ns'])) for r in rows)<2_000_000
    for k,ts in run['events'].items():
        assert abs(one(k)['sim_ns']/1e9-ts)<1e-7
    raw,smooth,final = map(only,('raw','smooth','final'))
    output = [r for r in rows if r['kind'].startswith('out_')]
    for stage in (raw,smooth,final):
        assert len(stage)>10 and all(0<=r['system_ns']-r['source_ns']<100_000_000 for r in stage)
        assert all(a['source_ns']<=b['source_ns'] for a,b in zip(stage,stage[1:]))
    assert len(gz)==len(output)==len(final)
    for sent,received,seen in zip(output,final,gz):
        assert sent['value']==received['value']==seen[1:] and sent['mono_ns']<=min(received['mono_ns'],seen[0])
    assert all(a[0]<b[0] for a,b in zip(gz,gz[1:]))
    assert any(r[1]>.03 for r in gz)
    cancel=run['mode']=='cancel'
    cut=one('cancel' if cancel else 'result')
    m=cut['mono_ns']
    assert one('accepted')['mono_ns']<m
    assert run['latched_reason']==cut['kind']
    for i,r in enumerate(rows):
        if r['kind'] in ('smooth','test_delayed'):
            out=rows[i+1]
            if r['mono_ns']<m:
                assert out['kind']=='out_forward' and out['value']==r['value']
            else:
                assert out['kind']=='out_blocked' and not any(out['value'])
    if cancel:
        assert m<one('out_cancel')['mono_ns']<one('cancel_rpc')['mono_ns']<one('ack')['mono_ns']<one('result')['mono_ns']
    future=[r for r in output if r['mono_ns']>=m]
    observed=[r for r in final if r['mono_ns']>=m]
    bridge=[r for r in gz if r[0]>=m]
    for trace in (future,observed):
        assert len(trace)>50 and not any(any(r['value']) for r in trace)
        stamps=np.array([r['sim_ns'] for r in trace])
        assert stamps[-1]>=one('observed')['sim_ns']-100_000_000
        assert np.diff(stamps).max()<100_000_000
    assert len(bridge)>50 and not any(any(r[1:]) for r in bridge)
    assert future[0]['kind']=='out_'+cut['kind']
    assert future[0]['sim_ns']==cut['sim_ns']
    delayed=only('test_delayed')
    assert len(delayed)==(3 if run['delayed_test'] else 0)
    prior=[r for r in smooth if r['mono_ns']<m][-1]
    if cancel:
        assert prior['value'][0]>.03
        if run['phase_ms'] is not None:
            assert run['phase_ms']<=(cut['sim_ns']-prior['sim_ns'])/1e6<run['phase_ms']+5
    for sample,lag in zip(delayed,(200,1500,2700)):
        assert sample['value']==prior['value']
        assert lag<=(sample['sim_ns']-cut['sim_ns'])/1e6<lag+40
    def ms(dt):
        return round(dt/1e6,3)
    def post(stream):
        return [r for r in stream if r['mono_ns']>=m and any(r['value'])]
    def sources(stream):
        return [ms(r['source_ns']-cut['system_ns']) for r in post(stream)]
    extra=post(smooth)
    return dict(final_count=len(final),gazebo_count=len(gz),zero_observations=len(bridge),
                close_to_gz_zero_host_ms=ms(bridge[0][0]-m),
                close_to_ros_zero_host_ms=ms(observed[0]['mono_ns']-m),
                close_to_send_host_ms=ms(future[0]['mono_ns']-m),
                last_smooth_to_close_sim_ms=ms(cut['sim_ns']-prior['sim_ns']),
                delayed_blocked=len(delayed),post_raw_source_host_ms=sources(raw),
                post_smooth_source_host_ms=sources(smooth),
                post_smooth_rx_sim_ms=[ms(r['sim_ns']-cut['sim_ns']) for r in extra],
                post_final_nonzero=sum(any(r['value']) for r in observed),
                post_gazebo_nonzero=sum(any(r[1:]) for r in bridge))


def audit(folder,radius):
    run,t,truth,_,estimate,scans,poses=audit28.trace(folder)
    cancel=run['mode']=='cancel'
    events=run['events']
    graph=run['graph']
    assert run['sim_time'] and run['map_sha256']==room.DIGEST and run['localization']=='amcl'
    assert graph['publishers']==['tmr27_trial'] and graph['subscribers']==['tmr27_bridge','tmr27_trial']
    assert run['command']=='/tmr27_sim/drive' and not any('cmd_vel' in x for x in graph['topics'])
    assert graph['smoother_output']=='/tmr30_sim/smoothed' and graph['smoother_subscriber']=='tmr27_trial'
    assert {'planner_server','controller_server','amcl','bt_navigator','velocity_smoother'}<=set(graph['nodes'])
    assert hashlib.sha256((OLD/'tree.xml').read_bytes()).hexdigest()==run['bt_sha256']
    goal=deserialize_message((folder/'goal.cdr').read_bytes(),NavigateToPose.Goal)
    result=deserialize_message((folder/'result.cdr').read_bytes(),NavigateToPose.Result)
    p=goal.pose.pose
    assert not goal.behavior_tree and goal.pose.header.frame_id=='map'
    assert math.dist([p.position.x,p.position.y],GOAL)<1e-8 and p.orientation.w==1
    assert run['status']==(5 if cancel else 4) and run['code']==result.error_code==0
    if cancel:
        assert run['cancel_matched'] and run['cancel_ack']==0
        assert events['cancel']>=events['send']+run['offset_ms']/1000-1e-7
    for phase in ('before','after'):
        grid=deserialize_message((folder/(phase+'.cdr')).read_bytes(),Costmap)
        meta=grid.metadata
        assert grid.header.frame_id=='map' and room.GRID.shape==(meta.size_y,meta.size_x)
        assert np.allclose([meta.origin.position.x,meta.origin.position.y,meta.resolution],[*room.ORIGIN,room.CELL])
        assert (np.asarray(grid.data).reshape(room.GRID.shape)[room.GRID==0]==254).all()
    rows=read(folder/'timeline.json')
    summary=clocks(rows,read(folder/'gazebo_command.json'),run)
    def series(name):
        a=np.array(read(folder/(name+'.json')))
        assert np.isfinite(a).all() and (np.diff(a[:,0])>=0).all()
        return a
    for kind,name in [('raw','raw_command'),('smooth','smooth'),('final','command')]:
        values=series(name)
        assert np.allclose(values,[[r['sim_ns']/1e9,*r['value']] for r in rows if r['kind']==kind],atol=1e-9,rtol=0)
        assert not values[-1,1:].any()
    assert not series('feedback')[:,2].any()
    cmd,odom,world=map(series,('command','odom','world'))
    # Use the common run 29 stop checks. Its cancel branch assumed the last
    # sample stamped <= cancel was still moving. The zero can share that tick.
    final,stats=previous.terminal(cmd,odom,world,events,cancel=False)
    assert math.dist(world[0,1:3],room.START[:2])<.005
    dist=math.dist(final[:2],GOAL)
    if cancel:
        cut=next(r for r in rows if r['kind']=='cancel')
        last=[r for r in rows if r['kind']=='final' and r['mono_ns']<cut['mono_ns']][-1]
        assert cut['sim_ns']-last['sim_ns']<120_000_000 and last['value'][0]>.03
        assert events['cancel']<=events['ack']<=events['result']
        zero=next(r for r in rows if r['kind']=='final' and r['mono_ns']>cut['mono_ns'])
        assert not any(zero['value']) and abs(zero['sim_ns']/1e9-stats['zero_sim_s'])<1e-5
        ms=(zero['sim_ns']-cut['sim_ns'])/1e6
        assert 0<=ms<100
        moving=np.flatnonzero(np.max(np.abs(odom[:,4:]),axis=1)>previous.STOP['max_abs_component'])
        still=odom[moving[-1]+1,0]
        assert still>=events['cancel']
        stats.update(no_post_request_motion_command=True,cancel_to_zero_ms=ms,
                     cancel_to_still_sample_ms=round((still-events['cancel'])*1000,3))
        assert math.dist(final[:2],room.START[:2])>.05 and dist>.25
        now=events['cancel']
        assert odom[odom[:,0]<=now][-1,4]>.03
        p0=np.array([np.interp(now,world[:,0],axis) for axis in world[:,1:3].T])
        travel=np.linalg.norm(world[world[:,0]>=now,1:3]-p0,axis=1).max()
        summary.update(cancel_sim_s=round(now-events['send'],3),max_extra_world_mm=round(float(travel)*1000,3))
    else:
        assert dist<.05 and abs(final[2])<.12
    plans=read(folder/'plans.json')
    assert len(plans)>1 and np.all(np.diff([p['stamp'] for p in plans])>0)
    assert all(len(p['poses'])>=2 and math.dist(p['poses'][-1][:2],GOAL)<1e-5 for p in plans)
    assert min(room.distance(p['poses']) for p in plans)>room.RADIUS
    gap=room.distance(world[:,1:3])-radius
    assert gap>0
    return dict(status=run['status'],seed=run['seed'],scans=len(scans),plans=len(plans),
                world_goal_cm=round(dist*100,3),min_gap_cm=round(gap*100,3),**summary,**stats)


if __name__=='__main__':
    assert __debug__
    radius=setup()
    folders=[Path(x) for x in sys.argv[1:]] or [HERE/n for n in RUNS]
    print(json.dumps({f.name:audit(f,radius) for f in folders},indent=2))
