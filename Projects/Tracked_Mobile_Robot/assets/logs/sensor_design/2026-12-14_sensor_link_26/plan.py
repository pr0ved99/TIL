"""Use Jazzy ComputePathToPose in an empty loopback domain. No controller, no drivers."""
from contextlib import ExitStack
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_prefix, get_package_share_directory
from geometry_msgs.msg import PoseStamped, TransformStamped
from nav_msgs.msg import OccupancyGrid
from nav_msgs.srv import GetMap
from nav2_msgs.action import ComputePathToPose
from nav2_msgs.srv import GetCostmap, IsPathValid
import numpy as np
import rclpy
from rclpy.action import ActionClient
from rclpy.qos import QoSProfile, DurabilityPolicy
from rclpy.serialization import serialize_message
from tf2_ros import StaticTransformBroadcaster

from scene import HERE, ROOT, ROOM, START, GRID, ORIGIN, CELL, W, H, DIGEST, CONFIG, CASES, goal
sys.path.insert(0,str(ROOT/'05_ROS2_Integration/bench/encoder_odom'))
sys.path.insert(0,str(HERE.parent/'2026-12-14_sensor_link_18'))
from local_dds import check_local, UDP
from map_replay import background, spin


def save(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def pose(node, coords):
    m=PoseStamped()
    m.header.frame_id='map'
    m.header.stamp=node.get_clock().now().to_msg()
    p=m.pose
    p.position.x,p.position.y=coords[:2]
    p.orientation.z=math.sin(math.radians(coords[2])/2)
    p.orientation.w=math.cos(math.radians(coords[2])/2)
    return m


def checked(future,node,timeout=8):
    rclpy.spin_until_future_complete(node,future,timeout_sec=timeout)
    if not future.done() or future.result() is None:
        raise TimeoutError('Service or action unavailable')
    return future.result()


def graph(node):
    topics=sorted(v for v,_ in node.get_topic_names_and_types())
    nodes=sorted(node.get_node_names())
    forbidden=('cmd_vel','navigate_to_pose','follow_path','drive_bridge','controller_server',
               'velocity_smoother','bt_navigator','motor','wifi_motion')
    if any(f in v for v in topics+nodes for f in forbidden):
        raise RuntimeError('Unexpected control interface')
    return dict(nodes=nodes,topics=topics)


def check_grid(meta):
    assert abs(meta.resolution-CELL)<1e-6
    assert np.allclose([meta.origin.position.x,meta.origin.position.y],ORIGIN,rtol=0,atol=1e-6)
    assert abs(meta.origin.orientation.w-1)<1e-6


def plan(node,out):
    out.mkdir()
    maps=[]
    node.create_subscription(OccupancyGrid,'/map',maps.append,
        QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    action=ActionClient(node,ComputePathToPose,'/compute_path_to_pose')
    cost=node.create_client(GetCostmap,'/global_costmap/get_costmap')
    original=node.create_client(GetMap,"/map_server/map")
    valid=node.create_client(IsPathValid,'/is_path_valid')
    fixed=StaticTransformBroadcaster(node)
    tr=TransformStamped()
    p=pose(node,START)
    tr.header=p.header
    tr.child_frame_id='base_footprint'
    tr.transform.translation.x,tr.transform.translation.y=START[:2]
    tr.transform.rotation=p.pose.orientation
    fixed.sendTransform(tr)
    versions={}
    with ExitStack() as stack:
        def launch(package,executable,*args):
            package_xml=Path(get_package_share_directory(package))/'package.xml'
            versions[package]=ET.parse(package_xml).getroot().findtext('version')
            exe=Path(get_package_prefix(package))/'lib'/package/executable
            return stack.enter_context(background([str(exe),'--ros-args',*args],out/(executable+'.log')))
        launch('nav2_map_server','map_server','-p','yaml_filename:='+str(ROOM))
        launch('nav2_planner','planner_server','--params-file',str(CONFIG))
        manager=launch('nav2_lifecycle_manager','lifecycle_manager','-p','autostart:=true',
                       '-p','node_names:=[map_server,planner_server]')
        def ready():
            return (maps and 'Managed nodes are active' in (out/'lifecycle_manager.log').read_text()) or manager.poll() is not None
        spin(node,18,ready)
        if not maps or not ready() or manager.poll() is not None:
            raise RuntimeError('Check lifecycle startup logs')
        assert action.wait_for_server(timeout_sec=4)
        assert cost.wait_for_service(timeout_sec=4) and valid.wait_for_service(timeout_sec=4)
        current=maps[-1]
        assert (current.info.height,current.info.width)==GRID.shape
        check_grid(current.info)
        assert current.header.frame_id=='map'
        assert hashlib.sha256(np.asarray(current.data,dtype='i1').tobytes()).hexdigest()==DIGEST
        (out/'map.cdr').write_bytes(serialize_message(current))
        def fetch():
            v=checked(cost.call_async(GetCostmap.Request()),node).map
            assert (v.metadata.size_x,v.metadata.size_y)==(W,H)
            check_grid(v.metadata)
            assert v.header.frame_id=='map'
            return v
        spin(node,.6)
        v=fetch()
        array=np.asarray(v.data,dtype=np.uint8).reshape(H,W)
        assert (array[GRID==0]>=253).all() and np.any(array==0)
        (out/'costmap.cdr').write_bytes(serialize_message(v))
        (out/'costmap.bin').write_bytes(array.tobytes())
        # NavFn rounds the start index and clears only that cell in the planning copy.
        start_cell = np.floor((np.asarray(START[:2])-ORIGIN)/v.metadata.resolution+.5).astype(int)
        sx,sy = map(int,start_cell)
        assert GRID[sy,sx]==254 and array[sy,sx]<253
        def changed(costmap):
            after=np.asarray(costmap.data,dtype=np.uint8).reshape(H,W)
            rows,cols=np.where(after!=array)
            changes=[[int(i),int(j),int(array[j,i]),int(after[j,i])] for j,i in zip(rows,cols)]
            assert not changes or changes==[[sx,sy,int(array[sy,sx]),0]], changes
            return changes
        assert original.wait_for_service(timeout_sec=4)
        snap=graph(node)
        for pkg in ['nav2_navfn_planner','nav2_costmap_2d']:
            versions[pkg]=ET.parse(Path(get_package_share_directory(pkg))/'package.xml').getroot().findtext('version')
        save(out/'run.json',dict(start=START,grid_sha256=DIGEST,versions=versions,graph=snap,
                                 domain=int(os.environ['ROS_DOMAIN_ID']),use_start=False))
        for name,case in CASES.items():
            graph(node)
            point=goal(case)
            req=ComputePathToPose.Goal()
            req.goal=pose(node,point)
            req.use_start=False
            req.planner_id='GridBased'
            handle=checked(action.send_goal_async(req),node)
            assert handle.accepted
            reply=checked(handle.get_result_async(),node)
            res=reply.result
            (out/(name+'.cdr')).write_bytes(serialize_message(res))
            after=fetch()
            (out/(name+'.cost.bin')).write_bytes(bytes(after.data))
            delta=changed(after)
            path=res.path
            entries=[]
            for loc in path.poses:
                q=loc.pose.orientation
                entries.append([loc.pose.position.x,loc.pose.position.y,math.degrees(2*math.atan2(q.z,q.w))])
            check=None
            if entries:
                assert path.header.frame_id=='map'
                result=checked(valid.call_async(IsPathValid.Request(path=path)),node)
                check=dict(valid=result.is_valid,invalid=list(result.invalid_pose_indices))
            entry=dict(changed_costs=delta,goal=point,cell=case['cell'],status=reply.status,error_code=res.error_code,
                       error_msg=res.error_msg,check=check,poses=entries)
            save(out/(name+'.json'),entry)
            print(name,reply.status,res.error_code,len(entries),check,entries[:1],entries[-1:],flush=True)
        assert snap['nodes']==graph(node)['nodes']
        after_map=checked(original.call_async(GetMap.Request()),node).map
        check_grid(after_map.info)
        assert after_map.data==current.data and after_map.info==current.info
        (out/'map_after.cdr').write_bytes(serialize_message(after_map))
        spin(node,.6)
        idle=fetch()
        changed(idle)
        (out/'costmap_idle.bin').write_bytes(bytes(idle.data))


if __name__=='__main__':
    check_local(os.environ)
    if not all(os.getenv(k)==v for k,v in UDP.items()) or not __debug__:
        raise RuntimeError('Dedicated loopback profile and normal Python mode required')
    if subprocess.check_output(['ros2','node','list','--no-daemon','--spin-time','1.5']).strip():
        raise RuntimeError('Use an empty ROS domain')
    rclpy.init(args=[])
    n=rclpy.create_node('tmr26_path_check')
    try:
        plan(n,Path(sys.argv[1]))
    finally:
        n.destroy_node()
        rclpy.try_shutdown()
