"""ROOM-02: local Nav2 localization only, no recorded SLAM transform or control path."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import rclpy
import yaml
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import QoSProfile, DurabilityPolicy
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage

HERE = Path(__file__).resolve().parent
ROOM = HERE.parent / "2026-12-14_room_02"
BAG = ROOM / "run02"
OLD = HERE.parent / "2026-12-14_sensor_link_20"
sys.path.insert(0, str(OLD))
import amcl_replay
from analyze import stamp, yaw
from map_replay import background, spin
from local_dds import check_local, UDP


def localize(opts, node, work):
    out = opts.out.resolve()
    # Reuse the audited 20 filter. Its input selection is process-local.
    amcl_replay.SRC = BAG
    feed = np.array(amcl_replay.filtered(work))
    assert len(feed) == 3344 and np.all(np.diff(feed) > 0)
    layers = json.loads((ROOM / "layers.json").read_text())
    original = opts.map == "raw"
    grid = (BAG / "grid" if original else ROOM / "review") / "room.yaml"
    digest = layers["raw_sha256" if original else "grid_sha256"]
    cfg = yaml.safe_load((OLD / "realtime/amcl.yaml").read_text())
    params = cfg["amcl"]["ros__parameters"]
    assert params["scan_topic"] == "/c1_map/scan"
    # Sensitivity test only. The stored baseline and robot settings stay unchanged.
    if opts.alpha4 is not None:
        params['alpha4']=opts.alpha4
    if opts.offset:
        params["initial_pose"].update(x=.18, y=.10, yaw=math.radians(12))
    config = out / "amcl.yaml"
    config.write_text(yaml.safe_dump(cfg, sort_keys=False))
    poses, scans, tf, maps = [], [], [], []

    def on_tf(msg):
        tf.extend(t for t in msg.transforms if (t.header.frame_id, t.child_frame_id) == ("map", "odom"))

    node.create_subscription(OccupancyGrid, "/map", maps.append,
                             QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(PoseWithCovarianceStamped, "/amcl_pose", poses.append, 100)
    node.create_subscription(LaserScan, "/c1_map/scan", lambda m: scans.append(stamp(m)), 256)
    node.create_subscription(TFMessage, "/tf", on_tf, 512)
    log = out / "nav2.log"
    with background(["ros2", "launch", "nav2_bringup", "localization_launch.py", "use_sim_time:=True",
                     "autostart:=True", "use_composition:=False", "map:="+str(grid),
                     "params_file:="+str(config)], log) as nav:
        def ready():
            return maps and node.count_subscribers("/c1_map/scan") >= 2 and "Managed nodes are active" in log.read_text()
        spin(node, 20, ready)
        assert nav.poll() is None and ready()
        m = maps[-1]
        assert sha256(np.asarray(m.data,dtype='i1').tobytes()).hexdigest() == digest
        assert (m.info.width, m.info.height) == (115,116) and abs(m.info.resolution-.05) < 1e-7
        assert np.allclose([m.info.origin.position.x,m.info.origin.position.y,yaw(m.info.origin.orientation)],
                           layers['origin'],rtol=0,atol=1e-6)
        topics = dict(node.get_topic_names_and_types())
        assert "/pose" not in topics and not any("cmd_vel" in key for key in topics)
        with background(["ros2","bag","play",str(work/"isolated"),"--disable-keyboard-controls",
                         "--rate",str(opts.rate),"--delay","2.5","--clock","100"],out/"play.log") as player:
            spin(node, 30+(feed[-1]-feed[0])/opts.rate, lambda: player.poll() is not None)
            assert player.poll()==0
        spin(node,1.)
        assert nav.poll() is None and poses and tf
    print(opts.map, len(scans), len(poses), len(tf), flush=True)
    assert np.array_equal(scans,feed) and all(p.header.frame_id=="map" for p in poses)
    pa=np.array([(stamp(m),m.pose.pose.position.x,m.pose.pose.position.y,yaw(m.pose.pose.orientation),
                  m.pose.covariance[0],m.pose.covariance[7],m.pose.covariance[35]) for m in poses])
    ta=np.array([(stamp(t)-params["transform_tolerance"],t.transform.translation.x,
                  t.transform.translation.y,yaw(t.transform.rotation)) for t in tf])
    for a,name in [(ta,"map_odom"),(pa,"amcl")]:
        header="stamp,x,y,yaw_rad"+(",var_x,var_y,var_yaw" if name=="amcl" else "")
        np.savetxt(out/(name+".csv"),a,delimiter=",",header=header,fmt="%.9f",comments="")
        assert np.isfinite(a).all() and np.all(np.diff(a[:,0])>0)
    assert set(pa[:,0]) <= set(feed)
    assert len(ta)==len(feed) and np.allclose(ta[:,0],feed,rtol=0,atol=1e-6)
    result=dict(map=opts.map,rate=opts.rate,alpha4=params["alpha4"],initial_pose=params["initial_pose"],map_sha256=digest,
                input_scans=len(feed),pose_count=len(pa),tf_count=len(tf),first=feed[0],last=feed[-1],
                topics=sorted(topics),domain=int(os.environ['ROS_DOMAIN_ID']))
    (out/"playback.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("map",choices=("raw","review"))
    cli.add_argument("out",type=Path)
    cli.add_argument("--alpha4",type=float,choices=[.2,.8])
    cli.add_argument("--offset",action="store_true")
    cli.add_argument("--rate",type=float,default=5.)
    opts=cli.parse_args()
    check_local(os.environ)
    if not __debug__ or any(os.getenv(k)!=v for k,v in UDP.items()):
        cli.error("Use local_dds.py with an empty local domain")
    assert not subprocess.check_output(["ros2","node","list","--no-daemon"]).strip()
    opts.out.mkdir()
    rclpy.init()
    node=rclpy.create_node("room02_localization_observer")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            localize(opts,node,Path(tmp))
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
