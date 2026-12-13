"""Replay only recorded odom transforms, static mount and C1 data to a local Nav2 AMCL."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import rclpy
from rclpy.qos import QoSProfile, DurabilityPolicy
from rclpy.serialization import deserialize_message, serialize_message
import rosbag2_py
from nav_msgs.msg import OccupancyGrid
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import PoseWithCovarianceStamped
import yaml

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "2026-12-14_sensor_link_19/run02"
sys.path.insert(0, str(HERE.parent / "2026-12-14_sensor_link_18"))
from map_replay import background, spin
from analyze import stamp, yaw
from local_dds import check_local, UDP


def filtered(tmp):
    reader = rosbag2_py.SequentialReader()
    opt = rosbag2_py.ConverterOptions("", "")
    reader.open(rosbag2_py.StorageOptions(uri=str(SRC / "bag"), storage_id="mcap"), opt)
    out = rosbag2_py.SequentialWriter()
    out.open(rosbag2_py.StorageOptions(uri=str(tmp / "isolated"), storage_id="mcap"), opt)
    topics = {"/tf", "/tf_static", "/c1_map/scan"}
    for info in reader.get_all_topics_and_types():
        if info.name in topics:
            out.create_topic(info)
    times = []
    tf_times = []
    while reader.has_next():
        topic, payload, t = reader.read_next()
        if topic not in topics:
            continue
        if topic == "/c1_map/scan":
            msg = deserialize_message(payload, LaserScan)
            assert msg.header.frame_id == "c1_live_laser"
            times.append(stamp(msg))
        else:
            msg = deserialize_message(payload, TFMessage)
            if topic == "/tf":
                msg.transforms = [
                    tr
                    for tr in msg.transforms
                    if tr.header.frame_id == "odom" and tr.child_frame_id == "base_footprint"
                ]
                if not msg.transforms:
                    continue
                tf_times.extend(stamp(tr) for tr in msg.transforms)
                payload = serialize_message(msg)
            assert all(
                tr.header.frame_id != "map" and tr.child_frame_id != "map" for tr in msg.transforms
            )
        out.write(topic, payload, t)
    del out
    assert tf_times[0] < times[0] < times[-1] < tf_times[-1]
    return times


def matching(z, reference, xy, turn, stats):
    # Recorded SLAM timestamps in poses.csv are rounded to six decimals.
    close = abs(z[:, 0] - reference[:, 0]) <= 1e-6
    return dict(pairs=int(sum(close)), xy_m=stats(xy[close]), yaw_deg=stats(turn[close]))


def run(args, tmp):
    out = args.out.resolve()
    times = filtered(tmp)
    config = yaml.safe_load(
        (HERE.parents[3] / "05_ROS2_Integration/src/tmr_sim/config/nav2_params.yaml").read_text()
    )
    cfg = config["amcl"]["ros__parameters"]
    cfg.update(
        scan_topic="/c1_map/scan",
        laser_min_range=0.25,
        laser_max_range=15.0,
        update_min_d=0.04,
        update_min_a=0.05,
        set_initial_pose=True,
        initial_pose=dict(x=args.x, y=args.y, z=0.0, yaw=math.radians(args.yaw)),
        transform_tolerance=0.2,
        random_seed=42,
    )
    params = out / "amcl.yaml"
    params.write_text(yaml.safe_dump({"amcl": config["amcl"]}, sort_keys=False))
    node = rclpy.create_node("tmr_observe_localization")
    poses, scans, maps, tf = [], [], [], []
    latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    node.create_subscription(OccupancyGrid, "/map", maps.append, latched)
    node.create_subscription(PoseWithCovarianceStamped, "/amcl_pose", poses.append, 10)
    node.create_subscription(LaserScan, "/c1_map/scan", lambda s: scans.append(stamp(s)), 128)

    def transforms(m):
        tf.extend(
            tr for tr in m.transforms if tr.header.frame_id == "map" and tr.child_frame_id == "odom"
        )

    node.create_subscription(TFMessage, "/tf", transforms, 256)
    with background(
        [
            "ros2",
            "launch",
            "nav2_bringup",
            "localization_launch.py",
            "use_sim_time:=True",
            "autostart:=True",
            "use_composition:=False",
            "map:=" + str(SRC / "grid/room.yaml"),
            "params_file:=" + str(params),
        ],
        out / "nav2.log",
    ) as nav:
        spin(
            node,
            15,
            lambda: (
                maps
                and node.count_subscribers("/c1_map/scan") >= 2
                and "Managed nodes are active" in (out / "nav2.log").read_text()
            ),
        )
        assert nav.poll() is None and maps and node.count_subscribers("/c1_map/scan") >= 2
        grid = hashlib.sha256(np.asarray(maps[-1].data, dtype="i1").tobytes()).hexdigest()
        assert grid == json.loads((SRC / "reload.json").read_text())["grid_sha256"]
        topics = dict(node.get_topic_names_and_types())
        assert "/pose" not in topics and not any("cmd_vel" in name for name in topics)
        with background(
            [
                "ros2",
                "bag",
                "play",
                str(tmp / "isolated"),
                "--disable-keyboard-controls",
                "--rate",
                str(args.rate),
                "--delay",
                "2.5",
                "--clock",
                "100",
            ],
            out / "play.log",
        ) as playback:
            spin(node, 230 / args.rate + 20, lambda: playback.poll() is not None)
            assert playback.poll() == 0
        spin(node, 1)
        print("scans, poses, map->odom", len(scans), len(poses), len(tf), flush=True)
        assert nav.poll() is None and scans == times and len(poses) > 5 and tf
    node.destroy_node()
    assert all(m.header.frame_id == "map" for m in poses)
    a = np.array(
        [
            (
                stamp(m),
                m.pose.pose.position.x,
                m.pose.pose.position.y,
                yaw(m.pose.pose.orientation),
                m.pose.covariance[0],
                m.pose.covariance[7],
                m.pose.covariance[35],
            )
            for m in poses
        ]
    )
    assert np.isfinite(a).all() and min(np.diff(a[:, 0])) > 0 and set(a[:, 0]) <= set(times)
    ref = np.loadtxt(SRC / "poses.csv", delimiter=",", skiprows=1)
    ref[:, 3] = np.unwrap(np.deg2rad(ref[:, 3]))
    nearest = np.argmin(abs(a[:, 0, None] - ref[:, 0]), axis=1)
    keep = abs(ref[nearest, 0] - a[:, 0]) <= 0.11
    z = a[keep]
    xy = np.linalg.norm(z[:, 1:3] - ref[nearest[keep], 1:3], axis=1)
    turn = abs(np.rad2deg(np.angle(np.exp(1j * (z[:, 3] - ref[nearest[keep], 3])))))
    np.savetxt(
        out / "amcl.csv",
        a,
        fmt="%.9f",
        delimiter=",",
        header="stamp,x,y,yaw_rad,var_x,var_y,var_yaw",
        comments="",
    )

    def stats(v):
        return dict(zip(("median", "p95", "max"), np.percentile(v, [50, 95, 100]).round(4).tolist()))

    result = dict(
        start=[args.x, args.y, args.yaw],
        rate=args.rate,
        scans=len(scans),
        amcl_poses=len(poses),
        map_to_odom=len(tf),
        grid_sha256=grid,
        nearby_pairs=len(z),
        same_scan=matching(z, ref[nearest[keep]], xy, turn, stats),
        span_s=round(a[-1, 0] - a[0, 0], 3),
        last_xy=a[-1, 1:3].round(4).tolist(),
        last_yaw_deg=round(np.rad2deg(a[-1, 3]), 3),
        nearest_delta_s=stats(abs(z[:, 0] - ref[nearest[keep], 0])),
        xy_m=stats(xy),
        yaw_deg=stats(turn),
        after_75_seconds_xy_m=stats(xy[z[:, 0] > times[0] + 75]),
    )
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    for k, v in [("rate", 3.0), ("x", 0.0), ("y", 0.0), ("yaw", 0.0)]:
        p.add_argument("--" + k, default=v, type=float)
    args = p.parse_args()
    check_local(os.environ)
    if (
        any(os.getenv(k) != v for k, v in UDP.items())
        or subprocess.check_output(["ros2", "node", "list", "--no-daemon"]).strip()
    ):
        p.error("Use an unused local domain with local_dds.py")
    args.out.mkdir()
    rclpy.init()
    try:
        with tempfile.TemporaryDirectory() as t:
            run(args, Path(t))
    finally:
        rclpy.try_shutdown()
