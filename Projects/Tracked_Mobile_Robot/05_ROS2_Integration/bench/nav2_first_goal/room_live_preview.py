"""Stationary ROOM-02 preview on local DDS using system time. No robot transport."""
import argparse
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time

from geometry_msgs.msg import PoseWithCovarianceStamped
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import OccupancyGrid, Odometry, Path as Route
import numpy as np
import rclpy
from rclpy.action import ActionClient
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import Imu, LaserScan
from tf2_msgs.msg import TFMessage

from nav2_input import Nav2Input
from nav2_sensors import Nav2Sensors
from room_costmaps import Costmaps
from room_preview import (SEED, SMOOTH, TRAVEL, UDP, Room, activate, background, bringup,
                          check_local, require, run_action, seed_config, spin, stamp,
                          transform, validate_grid, yaw)
from room_data import interpolate, mount, points

INPUTS = {"scan": (LaserScan, "/c1_map/scan", "c1_live_laser"),
          "odom": (Odometry, "/odom", "odom"),
          "wheel": (Odometry, "/wheel/odom", "odom"),
          "imu": (Imu, "/imu/data", "imu_link")}


class Stationary:
    def __init__(self):
        self.static = {}
        self.scans = {}
        self.poses = []
        self.counts = dict.fromkeys(INPUTS, 0)
        self.sensors = Nav2Sensors()

    def mounting(self, packet):
        for tr in packet.transforms:
            require("map" not in (tr.header.frame_id, tr.child_frame_id), "unexpected static map")
            self.static[tr.child_frame_id] = tr

    def receive(self, key, msg):
        require(msg.header.frame_id == INPUTS[key][2], "wrong frame for "+key)
        t = stamp(msg)
        if key in ("odom", "wheel"):
            require(msg.child_frame_id == "base_footprint", "wrong odometry child")
            if key == "odom":
                pose = msg.pose.pose
                xy = pose.position
                angle = yaw(pose.orientation)
                if self.poses:
                    last, x, y, a = self.poses[0]
                    require(t > self.poses[-1][0] and math.hypot(xy.x-x, xy.y-y) < .04
                            and abs(math.remainder(angle-a, math.tau)) < .05,
                            "expected stationary increasing odometry")
                self.poses.append((t, xy.x, xy.y, angle))
        elif key == "scan":
            require(not self.scans or t > next(reversed(self.scans)), "non-increasing C1 header")
            self.scans[t] = msg
        self.counts[key] += 1
        self.sensors.observe(key, t)

    def ready(self):
        return (all(self.counts.values()) and len(self.scans) > SEED and
                self.poses[-1][0] > list(self.scans)[SEED] and
                all(k in self.static for k in ("base_link", "laser_frame", "c1_live_laser")))

    def seed(self, room, tmp):
        laser = mount(self.static)
        times, *coords = zip(*self.poses)
        scans = list(self.scans)[:SEED+1]
        odom, _ = interpolate(np.array(times), np.array(coords).T, np.array(scans))
        clouds = [points(self.scans[t], laser) for t in scans]
        require(all(len(c) for c in clouds), "empty scan for initialization")
        return seed_config(room, odom, clouds, tmp)

    def snapshot(self):
        return dict(system_ns=time.time_ns(), **{key+"_ns": t for key, t in self.sensors.stamps.items()})

    def verify(self, node):
        require(not node.count_publishers("/clock"), "unexpected playback clock")
        for _, topic, _ in INPUTS.values():
            require(node.count_publishers(topic) == 1, "expected exactly one source for "+topic)
        reason = self.sensors.check()
        require(not reason, reason)


def run(node, out, tmp, costmaps=None, *, viewer=None, sensor_wait_s=120):
    room, live = Room(), Stationary()
    watch = Costmaps(node, room, costmaps) if costmaps else None
    maps, poses, plans = [], [], []
    durable = QoSProfile(depth=32, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    node.create_subscription(TFMessage, "/tf_static", live.mounting, durable)
    node.create_subscription(OccupancyGrid, "/map", maps.append, durable)
    node.create_subscription(PoseWithCovarianceStamped, "/amcl_pose", poses.append, durable)
    node.create_subscription(Route, "/plan", plans.append, 10)

    def callback(key):
        def observe(msg):
            live.receive(key, msg)
        return observe

    for key, (cls, topic, _) in INPUTS.items():
        node.create_subscription(cls, topic, callback(key), 64)
    fixture = json.loads((TRAVEL/"session.json").read_text())
    adapter = Nav2Input(fixture["ws"][0][1].split(",v=")[1], sensors=live.sensors)
    adapter.subscribe(node, SMOOTH, use_header=False)
    action = ActionClient(node, NavigateToPose, "/navigate_to_pose")
    summary = dict(mode="PC_ONLY", ack="synthetic", bag=None, clock="system",
                   map_sha256=room.digest, seed_scans=SEED)
    print("Waiting for local stationary sensors", flush=True)
    spin(node, sensor_wait_s, live.ready)
    require(live.ready(), "missing initial sensors")
    live.verify(node)
    config, params = live.seed(room, tmp)
    summary["initial_pose"] = params["initial_pose"]
    print("ROOM-02 seed", summary["initial_pose"], flush=True)
    with ExitStack() as stack:
        launch = bringup(stack, out, system=True, costmaps=costmaps)
        log = out/"localization.log"
        local = ["ros2", "launch", "nav2_bringup", "localization_launch.py",
                 "autostart:=True", "use_sim_time:=False", "use_composition:=False",
                 "map:="+str(room.yaml), "params_file:="+str(config)]
        stack.enter_context(background(local, log))
        spin(node, 15., lambda: maps and poses)
        require(maps and poses, "missing map or AMCL pose")
        validate_grid(maps[-1], room)
        activate(launch)

        def active():
            return (action.server_is_ready() and
                    "Managed nodes are active" in (out/"lifecycle_manager.log").read_text())

        spin(node, 15., active)
        require(active(), "Nav2 activation failed")
        if watch:
            spin(node, 3., lambda: watch.ready(time.time_ns()))
            watch.capture(out, time.time_ns(), summary)
        live.verify(node)
        before = live.counts.copy()
        run_action(node, adapter, action, fixture, summary, live.snapshot, poses, plans, watch)
        summary.update(amcl_updates=len(poses), inputs_before=before, inputs_after=live.counts)
        pose = summary["pose_xy_yaw_deg"]
        xy_yaw = [*pose[:2], math.radians(pose[2])]
        scan = live.scans[summary["scan_ns"]]
        cloud = points(scan, mount(live.static))
        require(len(cloud) > 0, "empty AMCL scan")
        dist = room.distances(cloud, xy_yaw)
        summary["scan_xy"] = transform(cloud, xy_yaw).round(4).tolist()
        summary["aligned_points_10cm"] = int(np.sum(dist <= .1))
        summary["median_residual_m"] = float(np.median(dist))
        (out/"preview.json").write_text(json.dumps(summary, allow_nan=False, indent=2)+"\n")
        print(summary["cause"], summary["status"], len(summary["sets"]), flush=True)
        require(summary["cause"] == "cancel" and len(summary["sets"]) == 10
                and any(s["v"] or s["w"] for s in summary["sets"]), "incomplete preview")
        require(all(summary["released_at"][k+"_ns"] > summary["accepted_at"][k+"_ns"]
                    for k in INPUTS), "not all sensor headers advanced")
        live.verify(node)
        if viewer is not None:
            require(viewer.poll() is None, "RViz closed during preview")
        print("PC PREVIEW COMPLETE", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--costmaps", choices=("static", "c1"))
    parser.add_argument("--sensor-wait-s", type=int, choices=(120, 240), default=120,
                        help="Initial stationary sensor wait only (default: 120 seconds)")
    parser.add_argument("--rviz", action="store_true",
                        help="Show the observation-only ROOM-02 view on the isolated live domain")
    args = parser.parse_args()
    check_local(os.environ)
    require(__debug__ and all(os.getenv(k) == v for k, v in UDP.items()), "use local_dds.py")
    require(not subprocess.check_output(["ros2", "node", "list", "--no-daemon"]).strip(),
            "use a separate empty domain")
    args.out.mkdir(parents=True)
    rclpy.init(args=[])
    node = rclpy.create_node("tmr_live_room_preview")
    try:
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as displays:
            # Start the viewer after the empty-domain check and before the first sensor burst.
            viewer = None
            if args.rviz:
                config = Path(__file__).with_name("room02_preview.rviz")
                viewer = displays.enter_context(background(
                    ["rviz2", "-d", str(config)], args.out/"rviz.log"))
            run(node, args.out, Path(tmp), args.costmaps, viewer=viewer,
                sensor_wait_s=args.sensor_wait_s)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
