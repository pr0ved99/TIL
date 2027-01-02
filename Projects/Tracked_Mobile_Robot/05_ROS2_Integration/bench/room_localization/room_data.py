"""Offline ROOM-02 comparison with three earlier recordings in the same room."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from nav_msgs.msg import Odometry
import rosbag2_py
from rclpy.serialization import deserialize_message, serialize_message
from scipy.ndimage import distance_transform_edt
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from sensor_msgs.msg import Imu, LaserScan
from tf2_msgs.msg import TFMessage
import yaml

HERE = Path(__file__).resolve().parent
LOG = HERE.parents[2] / "assets/logs/sensor_design"
ROOM = LOG / "2026-12-14_room_02"
CONFIG = LOG / "2026-12-14_room_02_amcl/review/amcl.yaml"
CASES = {19: ("run02", 2177), 24: ("run01", 982), 25: ("run01", 1348)}
SEED = 12
sys.path.insert(0, str(LOG / "2026-12-14_sensor_link_18"))
from analyze import mount, yaw
sys.path.insert(0, str(LOG / "2026-12-14_room_02_slip"))
from scan_delta import points, rot


def require(ok, what):
    if not ok:
        raise ValueError(what)


def stamp(msg):
    s = msg.header.stamp
    return s.sec*10**9+s.nanosec


def compose(frame, pose):
    return np.r_[rot(frame[2]) @ pose[:2] + frame[:2], frame[2]+pose[2]]


def transform(xy, pose):
    return xy @ rot(pose[2]).T + pose[:2]


def interpolate(times, poses, scans):
    require(len(times) == len(poses) and np.all(np.diff(times) > 0)
            and np.all(np.diff(scans) > 0) and times[0] < scans[0] <= scans[-1] < times[-1],
            "unordered or unbracketed sample")
    j = np.searchsorted(times, scans)
    gaps = times[j]-times[j-1]
    require(gaps.max() <= 100_000_000, "odometry gap over 100 ms")
    values = np.array(poses, dtype=float)
    values[:, 2] = np.unwrap(values[:, 2])
    ratio = ((scans-times[j-1])/gaps)[:, None]
    return values[j-1] + ratio*(values[j]-values[j-1]), gaps


def sensor_only(topic, packet):
    if topic == "/tf":
        packet.transforms = [tr for tr in packet.transforms
                             if (tr.header.frame_id, tr.child_frame_id) == ("odom", "base_footprint")]
    elif topic == "/tf_static":
        require(all("map" not in (tr.header.frame_id, tr.child_frame_id)
                    for tr in packet.transforms), "recorded map frame")
    else:
        raise ValueError("unexpected transform topic")
    return packet.transforms


def recording(case, isolated=None):
    """Optionally write an allowlisted bag, excluding the 12 initial search scans."""
    run, total = CASES[case]
    bag = LOG/f"2026-12-14_sensor_link_{case}"/run/"bag"
    return sensor_bag(bag, isolated, expected=total)


def sensor_bag(bag, isolated=None, *, expected=None, include_odom=False):
    """Keep only measured frames and scans. Never replay a map pose or a command."""
    reader = rosbag2_py.SequentialReader()
    conv = rosbag2_py.ConverterOptions("", "")
    reader.open(rosbag2_py.StorageOptions(uri=str(bag), storage_id="mcap"), conv)
    topics = {"/tf": "tf2_msgs/msg/TFMessage", "/tf_static": "tf2_msgs/msg/TFMessage",
              "/c1_map/scan": "sensor_msgs/msg/LaserScan"}
    if include_odom:
        topics["/odom"] = topics["/wheel/odom"] = "nav_msgs/msg/Odometry"
        topics["/imu/data"] = "sensor_msgs/msg/Imu"
    metadata = [t for t in reader.get_all_topics_and_types() if t.name in topics]
    require({t.name: t.type for t in metadata} == topics, "missing or incompatible sensor topic")
    reader.set_filter(rosbag2_py.StorageFilter(topics=sorted(topics)))
    if isolated:
        writer = rosbag2_py.SequentialWriter()
        writer.open(rosbag2_py.StorageOptions(uri=str(isolated), storage_id="mcap"), conv)
        for info in metadata:
            writer.create_topic(info)
    static, scans, times, poses = {}, [], [], []
    while reader.has_next():
        topic, raw, t = reader.read_next()
        if topic == "/c1_map/scan":
            scan = deserialize_message(raw, LaserScan)
            require(scan.header.frame_id == "c1_live_laser", "unknown scan frame")
            scans.append(scan)
            if len(scans) <= SEED:
                continue
        elif topic == "/imu/data":
            require(deserialize_message(raw, Imu).header.frame_id == "imu_link", "unknown IMU frame")
        elif topic in ("/odom", "/wheel/odom"):
            msg = deserialize_message(raw, Odometry)
            require((msg.header.frame_id, msg.child_frame_id) == ("odom", "base_footprint"),
                    "unexpected odometry frames")
        else:
            packet = deserialize_message(raw, TFMessage)
            transforms = sensor_only(topic, packet)
            if not transforms:
                continue
            for tr in transforms:
                if topic == "/tf_static":
                    static[tr.child_frame_id] = tr
                else:
                    pos = tr.transform.translation
                    times.append(stamp(tr))
                    poses.append((pos.x, pos.y, yaw(tr.transform.rotation)))
            raw = serialize_message(packet)
        if isolated:
            writer.write(topic, raw, t)
    if isolated:
        del writer
    require(len(scans) > SEED, "too few scans to localize")
    if expected is not None:
        require(len(scans) == expected, "different archive")
    stamps = np.array([stamp(s) for s in scans], dtype=np.int64)
    odom, gaps = interpolate(np.asarray(times), poses, stamps)
    laser = mount(static)
    clouds = [points(scan, laser) for scan in scans]
    require(all(len(p) > 0 for p in clouds), "empty scan")
    return stamps, odom, clouds, gaps, laser[0]


class Room:
    def __init__(self, *, raw=False):
        self.yaml = ROOM/("run02/grid/room.yaml" if raw else "review/room.yaml")
        cfg = yaml.safe_load(self.yaml.read_text())
        self.grid = np.asarray(Image.open(self.yaml.with_name(cfg["image"])))[::-1].copy()
        self.origin = np.asarray(cfg["origin"][:2])
        self.step = cfg["resolution"]
        layers = json.loads((ROOM/"layers.json").read_text())
        cells = np.where(self.grid == 0, 100, np.where(self.grid == 254, 0, -1)).astype("i1")
        self.digest = hashlib.sha256(cells.tobytes()).hexdigest()
        require(self.digest == layers["raw_sha256" if raw else "grid_sha256"] and cfg["origin"] == layers["origin"]
                and cfg["origin"][2] == 0 and self.step == layers["resolution_m"],
                "unexpected ROOM-02 geometry")
        self.marks = layers["marks_m"]
        self.tree = cKDTree(self.origin + (np.argwhere(self.grid == 0)[:, ::-1]+.5)*self.step)

    def distances(self, pts, pose):
        return self.tree.query(transform(pts, pose))[0]

    def candidates(self, cloud):
        """Same search scales as SENSOR-LINK-23, now using just the ROOM-02 review map."""
        def unique(size):
            return cloud[np.unique(np.floor(cloud/size), axis=0, return_index=True)[1]]

        dist = distance_transform_edt(self.grid != 0)*self.step
        xy = np.argwhere((self.grid == 254) & (dist >= .12))[:, ::-1]
        sparse, fine = unique(.08), unique(.035)
        pad = int(np.ceil(np.linalg.norm(sparse, axis=1).max()/self.step))+2
        field = np.pad(np.exp(-.5*(dist/.09)**2), pad)
        centers = (xy[:, 1]+pad)*field.shape[1]+xy[:, 0]+pad
        headings = np.deg2rad(np.arange(-180, 180, 3))
        scores = []
        for heading in headings:
            offsets = np.rint(sparse @ rot(heading).T/self.step).astype(int)
            shifts = offsets[:, 1]*field.shape[1]+offsets[:, 0]
            scores.append(field.ravel()[centers[:, None]+shifts].mean(axis=1))
        scores = np.array(scores)

        def loss(pose):
            return -np.exp(-.5*(self.distances(fine, pose)/.08)**2).mean()

        found = []
        for _ in range(7):
            a, i = np.unravel_index(np.argmax(scores), scores.shape)
            init = np.r_[self.origin+(xy[i]+.5)*self.step, headings[a]]
            close = np.linalg.norm(xy-xy[i], axis=1)*self.step < .35
            scores[np.ix_(np.cos(headings-headings[a]) > np.cos(np.deg2rad(18)), close)] = -1
            bound = np.array([.12, .12, .10])
            fit = minimize(loss, init, method="L-BFGS-B", bounds=list(zip(init-bound, init+bound)))
            x, y = np.floor((fit.x[:2]-self.origin)/self.step).astype(int)
            if (fit.success and 0 <= y < len(self.grid) and 0 <= x < self.grid.shape[1]
                    and self.grid[y, x] == 254):
                found.append((float(-fit.fun), fit.x))
        require(len(found) >= 2, "insufficient initialization candidates")
        return sorted(found, key=lambda item: -item[0])


def initialize(room, poses, clouds):
    require(len(poses) == len(clouds) == SEED, "use just the initialization scans")
    return room.candidates(np.vstack([transform(p, pose) for p, pose in zip(clouds, poses)]))
