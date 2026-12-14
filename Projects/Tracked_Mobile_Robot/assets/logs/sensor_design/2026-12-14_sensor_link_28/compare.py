"""Use one saved center path in a new Gazebo world. Only the virtual bridge sees velocity."""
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
from nav2_msgs.action import FollowPath, ComputePathToPose
from nav2_msgs.srv import GetCostmap
from tf2_ros import StaticTransformBroadcaster, Buffer, TransformListener
from rclpy.time import Time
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
    gz=GzNode()
    raw_commands=[]
    scans,poses,corrections,refs=[],[],[],[]
    commands,odom,world,feedback,maps=[],[],[],[],[]
    run=dict(mode=args.mode,seed=args.seed,sim_time=True,domain=int(os.environ['ROS_DOMAIN_ID']),
             versions={},events={},map_sha256=DIGEST,command=CMD)
    run.update(xy_override_m=.05,localization=args.localization,reference_sha256=SOURCE_DIGEST)
    events=run['events']
    def now():
        return node.get_clock().now().nanoseconds*1e-9
    def event(key):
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
    node.create_subscription(Twist,CMD,lambda m:commands.append([now(),*values(m)]),50)
    node.create_subscription(Twist,RAW,lambda m:raw_commands.append([now(),*values(m)]),50)
    node.create_subscription(OccupancyGrid,'/map',maps.append,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    cost=node.create_client(GetCostmap,'/local_costmap/get_costmap')
    action=ActionClient(node,FollowPath,'/follow_path')
    static=StaticTransformBroadcaster(node)
    tf=Buffer()
    listener=TransformListener(tf,node)
    def graph():
        topics=sorted(t for t,_ in node.get_topic_names_and_types())
        assert not any('cmd_vel' in t or 'navigate_to_pose' in t for t in topics)
        pubs=sorted(p.node_name for p in node.get_publishers_info_by_topic(CMD))
        subs=sorted(p.node_name for p in node.get_subscriptions_info_by_topic(CMD))
        assert [p.node_name for p in node.get_publishers_info_by_topic(RAW)]==['controller_server']
        assert sorted(p.node_name for p in node.get_subscriptions_info_by_topic(RAW))==['tmr27_trial','velocity_smoother']
        assert pubs==['velocity_smoother'] and subs==['tmr27_bridge','tmr27_trial'],(pubs,subs)
        return dict(nodes=sorted(node.get_node_names()),topics=topics,publishers=pubs,subscribers=subs)
    def capture():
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
        if args.localization=='wheel':
            tr=TransformStamped()
            start=pose(node,START)
            tr.header=start.header
            tr.child_frame_id='odom'
            tr.transform.translation.x,tr.transform.translation.y=START[:2]
            tr.transform.rotation=start.pose.orientation
            static.sendTransform(tr)
        else:
            launch('nav2_map_server','map_server','-r','__node:=room_reference',
                   '-p','topic_name:=reference_map','-p','yaml_filename:='+str(SOURCE))
            launch('nav2_amcl','amcl','--params-file',str(INPUT/'amcl.yaml'),'-r','map:=/reference_map')
        event('ready_world')
        launch('nav2_map_server','map_server','-p','yaml_filename:='+str(ROOM))
        params=BASE/'precise.yaml'
        launch('nav2_controller','controller_server','--params-file',str(params),'-r','cmd_vel:='+RAW)
        managed='[map_server,controller_server,velocity_smoother]'
        launch('nav2_velocity_smoother','velocity_smoother','--params-file',str(BASE/'smoother.yaml'),
                   '-r','cmd_vel:='+RAW,'-r','cmd_vel_smoothed:='+CMD)
        if args.localization=='amcl':
            managed='[map_server,room_reference,amcl,controller_server,velocity_smoother]'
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
            raw=(S26/'run01/center.cdr').read_bytes()
            planned=deserialize_message(raw,ComputePathToPose.Result)
            assert not planned.error_code and len(planned.path.poses)==42
            req=FollowPath.Goal(path=planned.path,controller_id='FollowPath',goal_checker_id='general_goal_checker',progress_checker_id='progress_checker')
            req.path.header.stamp=node.get_clock().now().to_msg()
            for pt,xyz in zip(req.path.poses,CENTER['poses']):
                assert np.allclose([pt.pose.position.x,pt.pose.position.y,math.degrees(yaw(pt.pose.orientation))],xyz,atol=1e-6)
                pt.header.stamp=req.path.header.stamp
            (out/'goal.cdr').write_bytes(serialize_message(req))
            event('send')
            def note(msg):
                feedback.append([now(),msg.feedback.distance_to_goal,msg.feedback.speed])
            handle=get(action.send_goal_async(req,feedback_callback=note))
            assert handle.accepted
            event('accepted')
            result=handle.get_result_async()
            if args.mode=='cancel':
                wait(lambda:result.done() or (now()>=events['send']+2 and commands and
                     abs(commands[-1][1])>.03 and abs(odom[-1][4])>.03 and math.dist(world[-1][1:3],START[:2])>.05),16,'moving')
                assert not result.done()
                event('cancel')
                reply=get(handle.cancel_goal_async())
                run['cancel_ack']=reply.return_code
                run['cancel_matched']=any(bytes(c.goal_id.uuid)==bytes(handle.goal_id.uuid) for c in reply.goals_canceling)
                event('ack')
            response=get(result,65)
            event('result')
            run.update(status=response.status,code=response.result.error_code,message=response.result.error_msg)
            (out/'result.cdr').write_bytes(serialize_message(response.result))
            wait(lambda:min(now(),world[-1][0],odom[-1][0])>=events['result']+2.9,12,'stop observation')
            event('observed')
            assert graph()==run['graph']
            print(run['status'],run['code'],world[-1],commands[-1:],odom[-1],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['arrive','cancel'])
    parser.add_argument('seed',type=int)
    parser.add_argument('output',type=Path)
    parser.add_argument('localization',choices=['amcl','wheel'])
    args=parser.parse_args()
    check_local(os.environ)
    if not __debug__ or not all(os.getenv(k)==v for k,v in UDP.items()):
        raise RuntimeError('Use local_dds.py with an isolated ROS domain and assertions enabled')
    if subprocess.check_output(['ros2','node','list','--no-daemon','--spin-time','1.5']).strip():
        raise RuntimeError('Use an empty domain')
    subprocess.run(['sha256sum','--quiet','-c','inputs.sha256'],cwd=HERE,check=True)
    args.output.mkdir()
    os.environ.update(GZ_PARTITION='tmr28_'+secrets.token_hex(10),GZ_IP='127.0.0.1')
    rclpy.init(args=[])
    node=rclpy.create_node('tmr27_trial',parameter_overrides=[rclpy.Parameter('use_sim_time',value=True)])
    try:
        simulate(node,args,args.output)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
