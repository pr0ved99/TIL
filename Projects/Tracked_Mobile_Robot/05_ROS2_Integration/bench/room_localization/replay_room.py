"""Nav2 localization-only replay of earlier C1 recordings, on loopback DDS."""
import argparse
import csv
import hashlib
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import rclpy
import yaml
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage

from room_data import CASES, CONFIG, HERE, SEED, Room, compose, initialize, recording, require, sensor_bag, stamp, yaw
from map_replay import background, spin
sys.path.insert(0, str(HERE.parent/"encoder_odom"))
from local_dds import check_local, UDP


def validate_grid(grid, room):
    origin = grid.info.origin
    require(hashlib.sha256(np.asarray(grid.data, dtype="i1").tobytes()).hexdigest() == room.digest
            and (grid.info.height, grid.info.width) == room.grid.shape
            and np.allclose((origin.position.x, origin.position.y), room.origin, rtol=0, atol=1e-6)
            and abs(yaw(origin.orientation)) < 1e-6
            and abs(grid.info.resolution-room.step) < 1e-7, "wrong map served")


def localize(node, room, config, bag, work, rate):
    maps, scans, poses, frames = [], [], [], []

    def transforms(msg):
        frames.extend(t for t in msg.transforms
                      if (t.header.frame_id, t.child_frame_id) == ("map", "odom"))

    node.create_subscription(OccupancyGrid, "/map", maps.append,
                             QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(PoseWithCovarianceStamped, "/amcl_pose", poses.append, 100)
    node.create_subscription(LaserScan, "/c1_map/scan", lambda m: scans.append(stamp(m)), 512)
    node.create_subscription(TFMessage, "/tf", transforms, 512)
    log = work/"localization.log"

    def ready():
        return (maps and node.count_subscribers("/c1_map/scan") >= 2
                and "Managed nodes are active" in log.read_text())

    with background(["ros2", "launch", "nav2_bringup", "localization_launch.py",
                     "autostart:=True", "use_sim_time:=True", "use_composition:=False",
                     "map:="+str(room.yaml), "params_file:="+str(config)], log) as nav:
        spin(node, 20, ready)
        require(nav.poll() is None and ready(), "localization startup failed")
        grid = maps[-1]
        validate_grid(grid, room)
        topics = dict(node.get_topic_names_and_types())
        require("/pose" not in topics and not any("cmd_vel" in key for key in topics),
                "unexpected ROS topic")
        with background(["ros2", "bag", "play", str(bag), "--disable-keyboard-controls",
                         "--rate", str(rate), "--delay", "2.5", "--clock", "100"], work/"play.log") as player:
            spin(node, 245/rate+30, lambda: player.poll() is not None)
            require(player.poll() == 0, "bag playback failed")
        spin(node, 1.)
        require(nav.poll() is None and poses and frames, "missing localization output")
    return scans, poses, frames


def seed_config(room, odom, clouds, work):
    seeds = initialize(room, odom[:SEED], clouds[:SEED])
    cfg = yaml.safe_load(CONFIG.read_text())
    params = cfg["amcl"]["ros__parameters"]
    initial = compose(seeds[0][1], odom[SEED])
    params["initial_pose"] = dict(x=float(initial[0]), y=float(initial[1]), z=0., yaw=float(initial[2]))
    config = work/"amcl.yaml"
    config.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return config, params


def replay(case, out, work, rate):
    room = Room()
    bag = work/"isolated"
    if isinstance(case, Path):
        times, odom, clouds, _, _ = sensor_bag(case, bag)
        target = out/"tf.csv"
        require(not target.exists(), "use a new output folder")
    else:
        times, odom, clouds, _, _ = recording(case, bag)
        target = out/f"tf{case}.csv"
    config, params = seed_config(room, odom, clouds, work)
    rclpy.init()
    node = rclpy.create_node("room02_replay_observer")
    try:
        scans, poses, frames = localize(node, room, config, bag, work, rate)
    finally:
        node.destroy_node()
        rclpy.shutdown()
    correction = round(params["transform_tolerance"]*1e9)
    tf_times = [stamp(t)-correction for t in frames]
    require(np.array_equal(scans, times[SEED:]) and np.array_equal(tf_times, scans),
            f"unmatched input and output times {len(scans)} scans, {len(frames)} transforms")
    updates = {stamp(m): m.pose.pose for m in poses}
    require(len(updates) == len(poses) and set(updates) <= set(scans)
            and all(m.header.frame_id == "map" for m in poses), "invalid AMCL estimates")
    rows = []
    for t, tr, op in zip(scans, frames, odom[SEED:]):
        p = tr.transform.translation
        transform = [p.x, p.y, yaw(tr.transform.rotation)]
        require(np.isfinite(transform).all(), "invalid transform")
        if t in updates:
            p = updates[t]
            x, y, a = compose(transform, op)
            delta = a-yaw(p.orientation)
            require(math.hypot(x-p.position.x, y-p.position.y) < 1e-4
                    and abs(math.atan2(math.sin(delta), math.cos(delta))) < 1e-4,
                    "direct estimate inconsistent with transform")
        rows.append([t, *[f"{v:.10f}" for v in transform], int(t in updates)])
    out.mkdir(exist_ok=True, parents=True)
    with target.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["scan_ns", "map_odom_x_m", "map_odom_y_m", "map_odom_yaw_rad", "update"])
        writer.writerows(rows)
    print(case, "scans", len(scans), "updates", len(updates), "first", rows[0], flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", help="archive number (19, 24, 25) or sensor MCAP folder")
    cli.add_argument("out", type=Path)
    cli.add_argument("--rate", type=float, choices=(3., 5.), default=5.)
    args = cli.parse_args()
    check_local(os.environ)
    require(__debug__ and all(os.getenv(k) == v for k, v in UDP.items()), "use local_dds.py")
    require(not subprocess.check_output(["ros2", "node", "list", "--no-daemon"]).strip(),
            "use a separate empty domain")
    case = int(args.case) if args.case in map(str, CASES) else Path(args.case)
    if isinstance(case, Path) and not case.is_dir():
        cli.error("expected an archive number or an existing MCAP folder")
    with tempfile.TemporaryDirectory() as temp:
        replay(case, args.out, Path(temp), args.rate)


if __name__ == "__main__":
    main()
