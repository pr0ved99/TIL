"""SENSOR-LINK-30. Isolated ROOM-02 simulation, derived from the archived run 29 harness."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_prefix, get_package_share_directory
import numpy as np
import rclpy
from rclpy.action import ActionClient
from rclpy.qos import QoSProfile, DurabilityPolicy, qos_profile_sensor_data
from rclpy.serialization import serialize_message, deserialize_message
from geometry_msgs.msg import Twist, TransformStamped
from nav_msgs.msg import Odometry, OccupancyGrid
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import Path as Plan
from nav2_msgs.srv import GetCostmap
from tf2_ros import StaticTransformBroadcaster, Buffer, TransformListener
from rclpy.time import Time
from output_gate import OutputGate
LOCAL=Path(__file__).resolve().parent
THIS=LOCAL.parent/'2026-12-14_sensor_link_29'
sys.path.insert(0,str(THIS))
import room02
SMOOTH='/tmr30_sim/smoothed'
sys.path.insert(0,str(THIS.parent/"2026-12-14_sensor_link_28"))
from room28 import HERE,S27,SOURCE,SOURCE_DIGEST,INPUT
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import PoseWithCovarianceStamped
from tf2_msgs.msg import TFMessage
from prepare import S26, START, CENTER, ROOT, CMD, GRID, DIGEST, BLOCK_ROWS
from scene import ROOM, CELL, ORIGIN
from plan import background, check_local, UDP, save, pose

BASE=S27/'inputs'
RAW='/tmr27_sim/controller'


def yaw(q):
    return math.atan2(2*(q.z*q.w+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))


def values(t):
    return [t.linear.x,t.linear.y,t.linear.z,t.angular.x,t.angular.y,t.angular.z]


def simulate(node,args,out):
    from rcl_interfaces.srv import GetParameters
    from gz.transport13 import Node as GzNode
    from gz.msgs10.pose_v_pb2 import Pose_V
    from gz.msgs10.twist_pb2 import Twist as GzTwist
    gz=GzNode()
    raw_commands=[]
    scans,poses,corrections,refs=[],[],[],[]
    commands,odom,world,feedback,maps=[],[],[],[],[]
    run=dict(mode=args.mode,seed=args.seed,sim_time=True,domain=int(os.environ['ROS_DOMAIN_ID']),
             versions={},events={},map_sha256=DIGEST,command=CMD)
    run.update(xy_override_m=.05,localization=args.localization,reference_sha256=SOURCE_DIGEST)
    run.update(offset_ms=args.offset_ms,phase_ms=args.phase_ms,delayed_test=args.delayed_test)
    events=run['events']
    timeline=[]
    gz_commands=[]
    def gz_cb(msg):
        gz_commands.append([time.monotonic_ns(),*values(msg)])
    assert gz.subscribe(GzTwist,'/model/tmr/cmd_vel',gz_cb)
    def log(kind, value=None, info=None):
        stamp=time.monotonic_ns()
        d=dict(kind=kind,mono_ns=stamp,system_ns=time.time_ns(),sim_ns=node.get_clock().now().nanoseconds)
        if value is not None:
            d['value']=list(value)
        if info is not None:
            d['source_ns']=int(info['source_timestamp'])
        timeline.append(d)
    pub=node.create_publisher(Twist,CMD,10)
    def send(values_,reason):
        msg=Twist()
        msg.linear.x,msg.angular.z=values_[0],values_[-1]
        log('out_'+reason,values_)
        pub.publish(msg)
    gate=OutputGate(send)
    smooth=[]
    def upstream(m,info):
        value=values(m)
        log('smooth',value,info)
        smooth.append([now(),*value])
        gate.receive(value)
    def final(m,info):
        log('final',values(m),info)
        commands.append([now(),*values(m)])
    def controller(m,info):
        log('raw',values(m),info)
        raw_commands.append([now(),*values(m)])
    node.create_subscription(Twist,SMOOTH,upstream,50)
    node.create_timer(.05,gate.heartbeat)
    delayed=[]
    def late_samples():
        if delayed and now()>=delayed[0][0]:
            _,sample=delayed.pop(0)
            log('test_delayed',sample)
            gate.receive(sample)
    node.create_timer(.01,late_samples)
    def now():
        return node.get_clock().now().nanoseconds*1e-9
    def event(key):
        log(key)
        events[key]=now()
        print(key,round(events[key],4),flush=True)
    def wait(fn,timeout,why):
        deadline=time.monotonic()+timeout
        while not fn():
            if time.monotonic()>deadline:
                raise TimeoutError(why,now(),len(odom),len(world),node.get_node_names())
            rclpy.spin_once(node,timeout_sec=.04)
    def get(f,timeout=6):
        wait(f.done,timeout,'ROS response')
        return f.result()
    def pose_cb(m):
        for p in m.pose:
            if p.name=='tmr':
                stamp=m.header.stamp
                world.append([stamp.sec+stamp.nsec*1e-9,p.position.x,p.position.y,yaw(p.orientation)])
                break
    def stamp(m):
        return m.header.stamp.sec+m.header.stamp.nanosec*1e-9
    def scan_cb(m):
        assert m.header.frame_id=='laser_frame' and len(m.ranges)==360
        if not scans:
            run['laser']=[m.angle_min,m.angle_increment,m.range_min,m.range_max]
        scans.append([stamp(m),*[round(x,5) if math.isfinite(x) else None for x in m.ranges]])
    def pose_amcl(m):
        assert m.header.frame_id=='map'
        p=m.pose.pose
        poses.append([stamp(m),p.position.x,p.position.y,yaw(p.orientation)])
    def correction(m):
        for tr in m.transforms:
            if tr.header.frame_id=='map' and tr.child_frame_id=='odom':
                p=tr.transform
                corrections.append([now(),stamp(tr),p.translation.x,p.translation.y,yaw(p.rotation)])
    node.create_subscription(LaserScan,'/scan',scan_cb,qos_profile_sensor_data)
    node.create_subscription(PoseWithCovarianceStamped,'/amcl_pose',pose_amcl,10)
    node.create_subscription(TFMessage,'/tf',correction,100)
    node.create_subscription(OccupancyGrid,'/reference_map',refs.append,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    def odom_cb(m):
        s=m.header.stamp
        p=m.pose.pose
        odom.append([s.sec+s.nanosec*1e-9,p.position.x,p.position.y,yaw(p.orientation),*values(m.twist.twist)])
    assert gz.subscribe(Pose_V,'/world/empty/dynamic_pose/info',pose_cb)
    node.create_subscription(Odometry,'/odom',odom_cb,qos_profile_sensor_data)
    node.create_subscription(Twist,CMD,final,50)
    node.create_subscription(Twist,RAW,controller,50)
    node.create_subscription(OccupancyGrid,'/map',maps.append,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    cost=node.create_client(GetCostmap,'/local_costmap/get_costmap')
    action=ActionClient(node,NavigateToPose,'/navigate_to_pose')
    plans=[]
    def record_plan(msg):
        if not msg.poses: return
        assert msg.header.frame_id=='map'
        plans.append(dict(at=now(),stamp=stamp(msg),poses=[
            [p.pose.position.x,p.pose.position.y,yaw(p.pose.orientation)] for p in msg.poses]))
    node.create_subscription(Plan,'/plan',record_plan,50)
    static=StaticTransformBroadcaster(node)
    tf=Buffer()
    listener=TransformListener(tf,node)
    def graph():
        topics=sorted(t for t,_ in node.get_topic_names_and_types())
        assert not any('cmd_vel' in t for t in topics)
        pubs=sorted(p.node_name for p in node.get_publishers_info_by_topic(CMD))
        subs=sorted(p.node_name for p in node.get_subscriptions_info_by_topic(CMD))
        assert [p.node_name for p in node.get_publishers_info_by_topic(RAW)]==['controller_server']
        assert sorted(p.node_name for p in node.get_subscriptions_info_by_topic(RAW))==['tmr27_trial','velocity_smoother']
        assert [p.node_name for p in node.get_publishers_info_by_topic(SMOOTH)]==['velocity_smoother']
        assert [p.node_name for p in node.get_subscriptions_info_by_topic(SMOOTH)]==['tmr27_trial']
        assert pubs==['tmr27_trial'] and subs==['tmr27_bridge','tmr27_trial'],(pubs,subs)
        return dict(nodes=sorted(node.get_node_names()),topics=topics,publishers=pubs,subscribers=subs,
                    smoother_output=SMOOTH,smoother_subscriber='tmr27_trial')
    def capture():
        save(out/'timeline.json',timeline)
        save(out/'gazebo_command.json',list(gz_commands))
        save(out/'smooth.json',smooth)
        run['latched_reason']=gate.reason
        save(out/'plans.json',plans)
        save(out/'raw_command.json',raw_commands)
        save(out/'run.json',run)
        for key,values_ in [('scans',scans),('poses',poses),('corrections',corrections)]:
            (out/(key+'.json')).write_text(json.dumps(values_,allow_nan=False,separators=(',',':'))+'\n')
        for name,records in [('world',list(world)),('odom',odom),('command',commands),('feedback',feedback)]:
            save(out/(name+'.json'),records)
    with ExitStack() as stack:
        stack.callback(capture)
        def launch(package,exe,*argv):
            path=Path(get_package_share_directory(package))/'package.xml'
            run['versions'][package]=ET.parse(path).getroot().findtext('version')
            command=str(Path(get_package_prefix(package))/'lib'/package/exe)
            return stack.enter_context(background([command,'--ros-args','-p','use_sim_time:=true',*argv],out/(('reference_server' if 'topic_name:=reference_map' in argv else exe)+'.log')))
        stack.enter_context(background(['gz','sim','-r','-s','--headless-rendering','--seed',str(args.seed),str(INPUT/'room.sdf')],out/'gazebo.log'))
        launch('ros_gz_bridge','parameter_bridge','-r','__node:=tmr27_bridge','-p','config_file:='+str(INPUT/'bridge.yaml'))
        wait(lambda:now()>1 and len(scans)>=6 and len(odom)>8 and len(world)>8 and tf.can_transform('odom','base_footprint',Time()),30,'world/clock/odometry/scan')
        assert math.dist(world[-1][1:3],START[:2])<.005 and abs(world[-1][3]-math.radians(START[2]))<.01,world[-1]
        assert math.hypot(*odom[-1][1:3])<.005 and abs(odom[-1][3])<.01,odom[-1]
        mount=TransformStamped()
        mount.header.frame_id='base_footprint'
        mount.child_frame_id='laser_frame'
        mount.transform.translation.x=.065
        mount.transform.translation.z=.095
        mount.transform.rotation.w=1.
        static.sendTransform(mount)
        launch('nav2_map_server','map_server','-r','__node:=room_reference',
               '-p','topic_name:=reference_map','-p','yaml_filename:='+str(SOURCE))
        launch('nav2_amcl','amcl','--params-file',str(INPUT/'amcl.yaml'),'-r','map:=/reference_map')
        event('ready_world')
        launch('nav2_map_server','map_server','-p','yaml_filename:='+str(ROOM))
        params=BASE/'precise.yaml'
        launch('nav2_controller','controller_server','--params-file',str(params),'-r','cmd_vel:='+RAW)
        launch('nav2_velocity_smoother','velocity_smoother','--params-file',str(BASE/'smoother.yaml'),
               '-r','cmd_vel:='+RAW,'-r','cmd_vel_smoothed:='+SMOOTH)
        launch('nav2_planner','planner_server','--params-file',str(THIS/'planner.yaml'))
        launch('nav2_bt_navigator','bt_navigator','--params-file',str(THIS/'navigator.yaml'),
               '-p','default_nav_to_pose_bt_xml:='+str(THIS/'tree.xml'))
        managed='[map_server,room_reference,amcl,planner_server,controller_server,velocity_smoother,bt_navigator]'
        manager=launch('nav2_lifecycle_manager','lifecycle_manager','-p','autostart:=true',
                       '-p','node_names:='+managed)
        wait(lambda:maps and action.server_is_ready() and cost.service_is_ready() and
             'Managed nodes are active' in (out/'lifecycle_manager.log').read_text(),25,'controller startup')
        assert manager.poll() is None
        assert hashlib.sha256(np.asarray(maps[-1].data,dtype='i1').tobytes()).hexdigest()==DIGEST
        if args.localization=='amcl':
            wait(lambda:refs and poses and len(corrections)>3,12,'AMCL updates')
            assert hashlib.sha256(np.asarray(refs[-1].data,dtype='i1').tobytes()).hexdigest()==SOURCE_DIGEST
            assert node.count_publishers('/amcl_pose')==1
            (out/'reference.cdr').write_bytes(serialize_message(refs[-1]))
        else:
            assert not poses and not corrections and not refs
        wait(lambda:node.count_subscribers(CMD)>=2 and node.count_publishers(CMD)==1,5,'isolated endpoints')
        event('active')
        wait(lambda:now()>=events['active']+1.,6,'costmap ready')
        run['graph']=graph()
        assert tf.can_transform('map','laser_frame',Time())
        assert 0<=now()-scans[-1][0]<.3 and sum(x is not None for x in scans[-1][1:])>60
        if args.localization=='amcl':
            assert now()-corrections[-1][0]<.3
            assert math.dist(poses[-1][1:3],START[:2])<.12,poses[-1]
        param=node.create_client(GetParameters,'/controller_server/get_parameters')
        assert param.wait_for_service(timeout_sec=4)
        names=['general_goal_checker.xy_goal_tolerance','general_goal_checker.yaw_goal_tolerance']
        measured=[v.double_value for v in get(param.call_async(GetParameters.Request(names=names))).values]
        assert measured==[.05,.12],measured
        run['tolerances']=measured
        for phase in ['before','after']:
            local=get(cost.call_async(GetCostmap.Request())).map
            (out/(phase+'.cdr')).write_bytes(serialize_message(local))
            meta=local.metadata
            assert local.header.frame_id=='map' and (meta.size_y,meta.size_x)==GRID.shape
            assert np.allclose([meta.origin.position.x,meta.origin.position.y,meta.resolution],[*ORIGIN,CELL],atol=1e-6,rtol=0)
            data=np.array(local.data).reshape(GRID.shape)
            assert (data[:BLOCK_ROWS]==254).all() and (data[GRID==0]>=253).all()
            if phase=='after':
                break
            assert not plans and not commands
            req=NavigateToPose.Goal(pose=pose(node,CENTER["goal"]),behavior_tree="")
            run["goal_xy_deg"]=CENTER["goal"]
            run["bt_sha256"]=hashlib.sha256((THIS/"tree.xml").read_bytes()).hexdigest()
            (out/'goal.cdr').write_bytes(serialize_message(req))
            # On any exception, request zero before shutting down the local processes.
            stack.callback(lambda: gate.stop('exception') if gate.state!='closed' else None)
            event('send')
            def note(msg):
                feedback.append([now(),msg.feedback.distance_remaining,msg.feedback.number_of_recoveries])
            handle=get(action.send_goal_async(req,feedback_callback=note))
            assert handle.accepted
            event('accepted')
            gate.accepted()
            result=handle.get_result_async()
            if args.mode=='cancel':
                wait(lambda:result.done() or (now()>=events['send']+args.offset_ms/1000 and commands and smooth and
                     abs(commands[-1][1])>.03 and abs(odom[-1][4])>.03 and math.dist(world[-1][1:3],START[:2])>.05),16,'moving')
                assert not result.done()
                # Vary the request phase within a smoother period, without stopping the executor.
                if args.phase_ms is not None:
                    count=len(smooth)
                    wait(lambda:len(smooth)>count,1,'phase reference')
                    phase_start=smooth[-1][0]
                    wait(lambda:now()>=phase_start+args.phase_ms/1000,1,'phase offset')
                assert not result.done() and smooth[-1][1]>.03 and odom[-1][4]>.03
                saved=smooth[-1][1:]
                event('cancel')
                gate.stop('cancel')
                log('cancel_rpc')
                cancel_future=handle.cancel_goal_async()
                if args.delayed_test:
                    delayed.extend((events['cancel']+lag,saved) for lag in (.2,1.5,2.7))
                reply=get(cancel_future)
                run['cancel_ack']=reply.return_code
                run['cancel_matched']=any(bytes(c.goal_id.uuid)==bytes(handle.goal_id.uuid) for c in reply.goals_canceling)
                event('ack')
            response=get(result,65)
            event('result')
            gate.stop('result')
            run.update(status=response.status,code=response.result.error_code,message=response.result.error_msg)
            (out/'result.cdr').write_bytes(serialize_message(response.result))
            wait(lambda:min(now(),world[-1][0],odom[-1][0])>=events['result']+2.9,12,'stop observation')
            event('observed')
            assert not delayed and gate.reason==args.mode.replace('arrive','result')
            assert graph()==run['graph']
            print(run['status'],run['code'],world[-1],commands[-1:],odom[-1],flush=True)



if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['arrive','cancel'])
    parser.add_argument('seed',type=int)
    parser.add_argument('output',type=Path)
    parser.add_argument('--offset-ms',type=int,default=2000,choices=range(2000,6001),metavar='2000..6000')
    parser.add_argument('--phase-ms',type=int,choices=range(0,33),metavar='0..32')
    parser.add_argument('--delayed-test',action='store_true')
    parser.set_defaults(localization='amcl')
    args=parser.parse_args()
    if args.mode=='arrive' and (args.delayed_test or args.phase_ms is not None):
        parser.error('delayed samples and phase selection are cancellation tests')
    check_local(os.environ)
    subprocess.run(['sha256sum','--quiet','-c','inputs.sha256'],cwd=LOCAL,check=True)
    if not __debug__ or not all(os.getenv(k)==v for k,v in UDP.items()):
        raise RuntimeError('Use local_dds.py with an isolated ROS domain and assertions enabled')
    if subprocess.check_output(['ros2','node','list','--no-daemon','--spin-time','1.5']).strip():
        raise RuntimeError('Use an empty domain')
    subprocess.run(['sha256sum','--quiet','-c','inputs.sha256'],cwd=HERE,check=True)
    subprocess.run(['sha256sum','--quiet','-c','inputs.sha256'],cwd=THIS,check=True)
    subprocess.run(['sha256sum','--quiet','-c','room02.sha256'],cwd=THIS,check=True)
    room02.validate_world()
    args.output.mkdir()
    os.environ.update(GZ_PARTITION='tmr30_'+secrets.token_hex(10),GZ_IP='127.0.0.1')
    rclpy.init(args=[])
    node=rclpy.create_node('tmr27_trial',parameter_overrides=[rclpy.Parameter('use_sim_time',value=True)])
    try:
        # Adapt the trial in this process only. No prior map, target, or strip is used.
        INPUT=room02.FOLDER
        SOURCE=room02.ROOM
        SOURCE_DIGEST=room02.REF_HASH
        GRID=room02.GRID
        DIGEST=room02.DIGEST
        CELL=room02.CELL
        ORIGIN=room02.ORIGIN
        CENTER=room02.CENTER
        START=room02.START
        ROOM=room02.FOLDER/'cost.yaml'
        BLOCK_ROWS=0
        simulate(node,args,args.output)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
