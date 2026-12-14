"""Build an isolated scan/odometry clip. No SLAM pose, recorded map or control topics."""
from pathlib import Path
import gzip
import hashlib
import json
import math
import sys

import numpy as np
from PIL import Image
import yaml
import rosbag2_py
from rclpy.serialization import deserialize_message, serialize_message
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OLD = HERE.parent / "2026-12-14_sensor_link_18"
MAP = HERE.parent / "2026-12-14_sensor_link_19/run02"
HAND = HERE.parent / "2026-12-14_sensor_link_21/run01"
sys.path.insert(0, str(OLD))
sys.path.insert(0, str(ROOT / "05_ROS2_Integration/bench/rplidar_c1"))
from analyze import mount, rotation, stamp, yaw, when
from room_mapper import mask_chassis


def load_map():
    config = yaml.safe_load((MAP / "grid/room.yaml").read_text())
    image = np.asarray(Image.open(MAP / "grid" / config["image"]))[::-1].copy()
    assert set(np.unique(image)) == {0,205,254} and config["origin"][2] == 0
    occupancy = np.where(image == 0, 100, np.where(image == 254, 0, -1)).astype("i1")
    sha = hashlib.sha256(occupancy.tobytes()).hexdigest()
    assert sha == json.loads((MAP / "reload.json").read_text())["grid_sha256"]
    return image, np.array(config["origin"][:2]), config["resolution"], sha


def interval(case):
    if case in ("forward", "turn"):
        src, field = (OLD/"run08","vx_mmps") if case=="forward" else (OLD/"run03","w_mradps")
        # Use controller time windows for trimming only. No commands are replayed.
        with gzip.open(src / "status.ndjson.gz") as f:
            rows = list(map(json.loads, f))
        idx = [i for i,r in enumerate(rows) if r["status"][field] > 0]
        assert idx == list(range(idx[0], idx[-1]+1))
        return src, when(rows[idx[0]])-5, when(rows[idx[-1]+1])+5
    assert case in ("hand","placed")
    # The gyro motion interval was recorded by the previous audit. Only use its times.
    from datetime import datetime
    timing = json.loads((HAND.parent / "result.json").read_text())["ekf"]["manual_motion"]
    start, end = [datetime.fromisoformat(timing[k]).timestamp() for k in ("first_fast","last_fast")]
    if case == "hand":
        return HAND, start-6, end+9
    return HAND, end+2, end+9


HOLDOUT_SEC = 1.5


def clip(case, dest=None):
    src, t0, t1 = interval(case)
    bag = rosbag2_py.SequentialReader()
    opt = rosbag2_py.ConverterOptions("", "")
    bag.open(rosbag2_py.StorageOptions(uri=str(src/"bag"),storage_id="mcap"),opt)
    allow = ("/tf_static","/tf","/c1_live/scan")
    meta = {v.name:v for v in bag.get_all_topics_and_types() if v.name in allow}
    bag.set_filter(rosbag2_py.StorageFilter(topics=list(allow)))
    frames, scans, dynamic = {}, [], []
    while bag.has_next():
        topic, data, received = bag.read_next()
        assert topic in meta
        if topic == "/c1_live/scan":
            m = deserialize_message(data,LaserScan)
            if t0 <= stamp(m) <= t1:
                scans.append((received, m))
        else:
            for tr in deserialize_message(data,TFMessage).transforms:
                if topic == "/tf_static":
                    if tr.child_frame_id in ("base_link","laser_frame","c1_live_laser"):
                        frames[tr.child_frame_id] = tr
                elif (tr.header.frame_id,tr.child_frame_id)==("odom","base_footprint"):
                    if t0-.45 <= stamp(tr) <= t1+.45:
                        dynamic.append((received,tr))
    offset, theta = mount(frames)
    assert src != MAP and set(meta) == set(allow)
    assert len(frames) == 3
    odom = np.array([(stamp(tr),tr.transform.translation.x,tr.transform.translation.y,
                      yaw(tr.transform.rotation)) for _,tr in dynamic])
    odom[:,3] = np.unwrap(odom[:,3])
    ticks = np.array([stamp(m) for _,m in scans])
    assert 0 < np.diff(ticks).min() and np.diff(ticks).max() < .25
    assert 0 < np.diff(odom[:,0]).min() and np.diff(odom[:,0]).max() < .05
    assert odom[0,0] < ticks[0] < ticks[-1] < odom[-1,0]
    if case in ("turn","forward"):
        assert len(scans)=={"turn":117,"forward":129}[case]
    masked = sum(mask_chassis(m,*offset,theta) for _,m in scans)
    if dest is not None:
        packets=[(min(dynamic[0][0],scans[0][0])-500000000, "/tf_static",
                  serialize_message(TFMessage(transforms=list(frames.values()))))]
        packets.extend((t, "/tf",serialize_message(TFMessage(transforms=[tr]))) for t,tr in dynamic
                       if stamp(tr)<ticks[-1]-HOLDOUT_SEC+.4)
        packets.extend((t,"/c1_live/scan",serialize_message(m)) for t,m in scans
                       if stamp(m)<ticks[-1]-HOLDOUT_SEC)
        writer=rosbag2_py.SequentialWriter()
        writer.open(rosbag2_py.StorageOptions(uri=str(dest),storage_id="mcap"),opt)
        for v in meta.values():
            writer.create_topic(v)
        for t,topic,data in sorted(packets):
            writer.write(topic, data, t)
        del writer
    points=[]
    for _,m in scans:
        ranges=np.asarray(m.ranges)
        sel=np.flatnonzero(np.isfinite(ranges) & (ranges >= .25) & (ranges <= min(15.,m.range_max)))
        angles=m.angle_min+sel*m.angle_increment+theta
        points.append(offset+ranges[sel,None]*np.column_stack((np.cos(angles),np.sin(angles))))
    return ticks,points,odom,masked


def as_pose(pos):
    return [round(float(pos[0]),4), round(float(pos[1]),4), round(math.degrees(pos[2]),3)]


if __name__ == "__main__":
    print(load_map()[3][:10])
    for name in ("forward","turn","hand","placed"):
        ts, pts, od, masked = clip(name)
        print(name,len(ts),np.ptp(ts),np.max(np.diff(ts)),od.shape,as_pose(od[0,1:]),as_pose(od[-1,1:]),masked,len(pts[0]))
