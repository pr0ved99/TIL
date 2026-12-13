"""Local-only SLAM replay of a contiguous turn or forward segment. Never connects to a device."""
import argparse
from collections import Counter
from contextlib import contextmanager
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

import numpy as np
from PIL import Image
import rclpy
import rosbag2_py
from nav_msgs.msg import OccupancyGrid
from lifecycle_msgs.srv import ChangeState
from lifecycle_msgs.msg import Transition
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.qos import QoSProfile, DurabilityPolicy
from rclpy.serialization import deserialize_message, serialize_message
from rosidl_runtime_py.utilities import get_message
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage
import yaml

from analyze import HERE, RUN, stamp, when, yaw, mount, rotation
from local_dds import check_local


def mask_body(scan, static):
    # Offline experiment only, using the current model's footprint in metres.
    offset, theta = mount(static)
    rays = np.asarray(scan.ranges)
    angle = scan.angle_min + np.arange(len(rays))*scan.angle_increment + theta
    valid = np.flatnonzero(np.isfinite(rays) & (rays >= scan.range_min))
    x = offset[0] + rays[valid]*np.cos(angle[valid])
    y = offset[1] + rays[valid]*np.sin(angle[valid])
    inside = valid[(np.abs(x)<=.135) & (np.abs(y)<=.134)]
    rays[inside] = np.nan
    return len(inside)


def clip(tmp, filter_body, forward=False):
    run = HERE/"run08" if forward else RUN
    command = "vx_mmps" if forward else "w_mradps"
    with gzip.open(run / "status.ndjson.gz") as f:
        rows = list(map(json.loads, f))
    drive = [i for i,r in enumerate(rows) if r["status"][command] > 0]
    t0, t1 = when(rows[drive[0]]) - 5, when(rows[drive[-1]+1]) + 5
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(run/"bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    topics = ("/tf_static", "/tf", "/c1_live/scan")
    types = {x.name:x for x in reader.get_all_topics_and_types() if x.name in topics}
    recorded, scan_stamps, odom_stamps = [], [], []
    static, removed = {}, 0
    while reader.has_next():
        topic, data, t = reader.read_next()
        if topic not in types:
            continue
        if topic == "/tf_static":
            static.update({p.child_frame_id:p for p in deserialize_message(data, TFMessage).transforms})
            recorded.append((round((t0-.8)*1e9), topic, data))
            continue
        m = deserialize_message(data, get_message(types[topic].type))
        if topic == "/tf":
            if not any(tr.header.frame_id=="odom" and tr.child_frame_id=="base_footprint" for tr in m.transforms):
                continue
            s = stamp(m.transforms[0])
            if not t0-.4 <= s <= t1+.4:
                continue
            odom_stamps.append(s)
        else:
            s = stamp(m)
            if not t0 <= s <= t1:
                continue
            if filter_body:
                removed += mask_body(m,static)
                data = serialize_message(m)
            scan_stamps.append(s)
        recorded.append((t, topic, data))
    assert len(scan_stamps)==(129 if forward else 117) and max(np.diff(scan_stamps)) < .15
    assert odom_stamps[0] < scan_stamps[0] < scan_stamps[-1] < odom_stamps[-1]
    assert min(np.diff(odom_stamps))>0 and max(np.diff(odom_stamps))<.05
    writer = rosbag2_py.SequentialWriter()
    writer.open(rosbag2_py.StorageOptions(uri=str(tmp/"clip"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    for meta in types.values():
        writer.create_topic(meta)
    for t, topic, data in sorted(recorded):
        writer.write(topic, data, t)
    del writer
    return scan_stamps, removed


@contextmanager
def background(cmd, log):
    with log.open("w") as f:
        proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            yield proc
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGINT)
                try:
                    proc.wait(8)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGTERM)
                    proc.wait(5)


def spin(node, seconds, until=lambda: False):
    end = time.monotonic()+seconds
    while time.monotonic()<end and not until():
        rclpy.spin_once(node, timeout_sec=.05)


def main(out, tmp, filter_body, forward=False):
    stem = "forward_map" if forward else "turn_map"
    stamps, removed = clip(tmp, filter_body, forward)
    old = HERE.parents[1] / "ros2/2026-12-12_c1_partial_map/run01/mapper.yaml"
    config = yaml.safe_load(old.read_text())
    config["slam_toolbox"]["ros__parameters"].update(min_laser_range=.25, map_update_interval=.5)
    params = out/"mapper.yaml"
    params.write_text(yaml.safe_dump(config, sort_keys=False))
    qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    node = rclpy.create_node("tmr_verify_" + stem)
    maps, poses, transforms, scans = [], [], [], []
    node.create_subscription(OccupancyGrid, "/map", maps.append, qos)
    node.create_subscription(PoseWithCovarianceStamped, "/pose", poses.append, 100)
    node.create_subscription(LaserScan,"/c1_live/scan", lambda m: scans.append(stamp(m)),
                             QoSProfile(depth=128))
    def tf(m):
        transforms.extend(x for x in m.transforms if x.header.frame_id=="map" and x.child_frame_id=="odom")
    node.create_subscription(TFMessage, "/tf", tf, 100)
    with background(["ros2","launch","slam_toolbox","online_sync_launch.py","use_sim_time:=true",
                     "slam_params_file:="+str(params)],out/"slam.log") as slam:
        spin(node, 10, lambda: node.count_subscribers("/c1_live/scan")>=2)
        assert slam.poll() is None and node.count_subscribers("/c1_live/scan")>=2
        # Ensure the local observer sees the full clip regardless of its spin latency.
        qos_file = tmp/"qos.yaml"
        qos_file.write_text("/c1_live/scan: {reliability: reliable, history: keep_last, depth: 128}\n")
        with background(["ros2","bag","play",str(tmp/"clip"),"--clock","50","--delay","2.5",
                         "--qos-profile-overrides-path",str(qos_file),
                         "--disable-keyboard-controls"],tmp/"play.log") as play:
            spin(node, 27, lambda: play.poll() is not None)
            assert play.poll()==0, (tmp/"play.log").read_text()[-400:]
        spin(node, 1)
        print("scan, pose, map tf, map",len(scans),len(poses),len(transforms),len(maps),flush=True)
        assert stamps==scans and len(poses)>1 and transforms and maps
        assert all(stamp(m) in stamps for m in poses)
        subprocess.run(["ros2","run","nav2_map_server","map_saver_cli","-t","/map","-f",stem,
                        "--fmt","pgm","--mode","trinary","--free","0.25","--occ","0.65","--ros-args",
                        "-p","save_map_timeout:=10.0","-p","map_subscribe_transient_local:=true"],
                       cwd=out, timeout=18, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        original = maps[-1]
    node.destroy_node()
    node = rclpy.create_node("tmr_verify_reload")
    reloaded = []
    node.create_subscription(OccupancyGrid,"/map",reloaded.append,qos)
    with background(["ros2","run","nav2_map_server","map_server","--ros-args","-p",
                     "yaml_filename:="+str(out/(stem+".yaml"))],tmp/"server.log") as server:
        lifecycle = node.create_client(ChangeState, "/map_server/change_state")
        assert lifecycle.wait_for_service(timeout_sec=8), (tmp/"server.log").read_text()[-450:]
        for step in (Transition.TRANSITION_CONFIGURE, Transition.TRANSITION_ACTIVATE):
            request = ChangeState.Request()
            request.transition.id = step
            future = lifecycle.call_async(request)
            rclpy.spin_until_future_complete(node, future, timeout_sec=8)
            assert future.done() and future.result().success, (tmp/"server.log").read_text()[-450:]
        spin(node,6,lambda:bool(reloaded))
        assert reloaded and server.poll() is None
    node.destroy_node()
    final = reloaded[-1]
    g = np.asarray(original.data,dtype=np.int8).reshape(original.info.height,-1)
    img = np.asarray(Image.open(out/(stem+".pgm")))[::-1]
    assert set(np.unique(img)) <= {0,205,254}
    assert np.array_equal(np.where(img==0,100,np.where(img==254,0,-1)),g)
    assert original.data==final.data and original.info.resolution==final.info.resolution
    assert (final.info.height,final.info.width)==g.shape and original.header.frame_id==final.header.frame_id=="map"
    a,b=original.info.origin.position,final.info.origin.position
    assert abs(a.x-b.x)<.001 and abs(a.y-b.y)<.001
    deg=[math.degrees(yaw(m.pose.pose.orientation)) for m in poses]
    (out/"poses.csv").write_text("scan_s,x_m,y_m,yaw_deg\n"+"".join(
        f"{stamp(m):.6f},{m.pose.pose.position.x:.5f},{m.pose.pose.position.y:.5f},{d:.3f}\n"
        for m,d in zip(poses,deg)))
    yy,xx = np.where(g==100)
    occupied = np.column_stack((a.x+(xx+.5)*original.info.resolution,a.y+(yy+.5)*original.info.resolution))
    start = poses[0].pose.pose
    rel = (occupied-[start.position.x,start.position.y]) @ rotation(yaw(start.orientation))
    inner = int(sum((np.abs(rel[:,0])<=.135) & (np.abs(rel[:,1])<=.134)))
    report=dict(masked_returns=removed,occupied_centres_in_start_footprint=inner,
                scans=len(scans),span_s=round(scans[-1]-scans[0],3),poses=len(poses),
                map_odom_tf=len(transforms),map_published=len(maps),
                yaw_change_deg=round(deg[-1]-deg[0],3),width=final.info.width,height=final.info.height,
                resolution_m=round(final.info.resolution,4),cells=Counter(original.data),
                pgm_and_map_server_match=int(g.size),grid_sha256=hashlib.sha256(g.tobytes()).hexdigest())
    (out/"result.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--mask-body",action="store_true",help="Exclude returns inside the model footprint")
    parser.add_argument("--forward",action="store_true",help="Replay run08 W instead of run03 A")
    args=parser.parse_args()
    check_local(os.environ)
    if subprocess.check_output(["ros2","node","list","--no-daemon"]).strip():
        parser.error("Choose an unused domain")
    args.out.mkdir()
    rclpy.init()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            main(args.out.resolve(), Path(tmp), args.mask_body, args.forward)
    finally:
        rclpy.try_shutdown()
