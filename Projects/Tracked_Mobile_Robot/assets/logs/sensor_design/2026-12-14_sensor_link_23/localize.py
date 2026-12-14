"""Replay a held-out drive against a locked map using only Nav2 localization nodes."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import rclpy
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from nav_msgs.msg import OccupancyGrid
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import PoseWithCovarianceStamped
import yaml

from inputs import HERE, MAP, HOLDOUT_SEC, clip, stamp, yaw, load_map
from local_dds import check_local, UDP
from map_replay import background, spin


def run(args, work, node):
    out=args.out.resolve()
    case=args.case
    times, _, _, masked = clip(case, work/"input")
    feed=times[times<times[-1]-HOLDOUT_SEC]
    seed=json.loads((HERE/"seeds.json").read_text())[case]
    assert times[0]==seed["first_stamp"] and times[-1]==seed["last_stamp"]
    x,y,heading=seed["candidates"][0]["pose"]
    if args.offset:
        x,y,heading=x+.18,y+.10,heading+12
    if args.origin:
        x,y,heading=0.,0.,0.
    conf=yaml.safe_load((HERE.parent/"2026-12-14_sensor_link_20/realtime/amcl.yaml").read_text())
    amcl=conf["amcl"]["ros__parameters"]
    amcl.update(scan_topic="/c1_live/scan",
                initial_pose=dict(x=x,y=y,z=0.,yaw=math.radians(heading)))
    config=out/"amcl.yaml"
    config.write_text(yaml.safe_dump(conf,sort_keys=False))
    poses,scans,tf,maps=[],[],[],[]
    def transform(msg):
        tf.extend(t for t in msg.transforms if (t.header.frame_id,t.child_frame_id)==("map","odom"))
    node.create_subscription(OccupancyGrid,"/map",maps.append,
                             QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(PoseWithCovarianceStamped,"/amcl_pose",poses.append,50)
    node.create_subscription(LaserScan,"/c1_live/scan",lambda m: scans.append(stamp(m)),
                             QoSProfile(depth=128,reliability=ReliabilityPolicy.BEST_EFFORT))
    node.create_subscription(TFMessage,"/tf",transform,256)
    navlog=out/"nav2.log"
    with background(["ros2","launch","nav2_bringup","localization_launch.py",
                     "use_sim_time:=True","autostart:=True","use_composition:=False",
                     "map:="+str(MAP/"grid/room.yaml"),"params_file:="+str(config)],navlog) as nav:
        def ready():
            return maps and node.count_subscribers("/c1_live/scan")>=2 and "Managed nodes are active" in navlog.read_text()
        spin(node,15,ready)
        assert nav.poll() is None and ready()
        m=maps[-1]
        digest=hashlib.sha256(np.asarray(m.data,dtype="i1").tobytes()).hexdigest()
        image,origin,cell,check=load_map()
        assert digest==check==seed["grid_sha256"]
        assert (m.info.height,m.info.width)==image.shape and abs(m.info.resolution-cell)<1e-7
        assert np.allclose([m.info.origin.position.x,m.info.origin.position.y],origin)
        assert abs(yaw(m.info.origin.orientation))<1e-6
        topics=dict(node.get_topic_names_and_types())
        assert "/pose" not in topics and not any("cmd_vel" in key for key in topics)
        with background(["ros2","bag","play",str(work/"input"),"--disable-keyboard-controls",
                         "--rate",str(args.rate),"--delay","2.5","--clock","100"],out/"play.log") as player:
            spin(node,30+(times[-1]-times[0])/args.rate,lambda: player.poll() is not None)
            assert player.poll()==0
        spin(node,1.)
        assert nav.poll() is None and poses and tf
    assert np.array_equal(scans,feed)
    assert all(m.header.frame_id=="map" for m in poses)
    pa=np.array([(stamp(m),m.pose.pose.position.x,m.pose.pose.position.y,yaw(m.pose.pose.orientation),
                  m.pose.covariance[0],m.pose.covariance[7],m.pose.covariance[35]) for m in poses])
    ta=np.array([(stamp(t)-amcl["transform_tolerance"],t.transform.translation.x,
                  t.transform.translation.y,yaw(t.transform.rotation)) for t in tf])
    for rows,name,cols in [(ta,"map_odom","scan_stamp,x,y,yaw_rad"),(pa,"amcl","stamp,x,y,yaw_rad,var_x,var_y,var_yaw")]:
        np.savetxt(out/(name+".csv"),rows,delimiter=",",header=cols,fmt="%.9f",comments="")
        assert np.isfinite(rows).all() and np.all(np.diff(rows[:,0])>0)
    print(case,"input",len(scans),"poses",len(poses),"TF",len(tf),
          "TF offsets",np.round([ta[0,0]-feed[0],ta[-1,0]-feed[-1]],5),flush=True)
    assert set(pa[:,0])<=set(feed)
    assert len(ta)==len(feed) and np.allclose(ta[:,0],feed,rtol=0,atol=1e-6)
    result=dict(case=case,rate=args.rate,initial_pose=[x,y,heading],map_sha256=digest,
                input_scans=len(feed),held_out=len(times)-len(feed),pose_count=len(poses),
                tf_count=len(tf),masked_in_full_clip=masked,first_scan=feed[0],last_scan=feed[-1])
    (out/"playback.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('case',choices=['forward','turn','hand','placed'])
    cli.add_argument('out',type=Path)
    cli.add_argument('--rate',type=float,default=1.)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--offset',action='store_true')
    mode.add_argument('--origin',action='store_true')
    args=cli.parse_args()
    check_local(os.environ)
    assert all(os.getenv(k)==v for k,v in UDP.items())
    assert not subprocess.check_output(["ros2","node","list","--no-daemon"]).strip()
    args.out.mkdir()
    rclpy.init()
    node=rclpy.create_node("tmr_independent_pose_observer")
    try:
        with tempfile.TemporaryDirectory() as path:
            run(args,Path(path),node)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
