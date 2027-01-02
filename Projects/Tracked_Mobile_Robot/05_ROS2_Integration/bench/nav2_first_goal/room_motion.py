"""Closed-loop ROOM-02 exercise on local DDS, using the PC board fixture only."""
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import subprocess
import time

import numpy as np
from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import OccupancyGrid, Path as Route
import rclpy
from rclpy.action import ActionClient
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.serialization import deserialize_message
import rosbag2_py
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage
from tf2_ros import StaticTransformBroadcaster
import yaml

from room_live_preview import INPUTS
from room_preview import (LOG, NAV, SMOOTH, TRAVEL, UDP, Costmaps, Room, activate, background, bringup,
                          check_graph, check_local, goal, request, require, spin, stamp,
                          validate_grid)
from room_data import CONFIG, compose, mount
from live_odom import BENCH_GYRO_STD, BENCH_VX_STD, gyro_message
from wheel_odom import WheelOdometry

REFERENCE = LOG/"2027-01-02_room02_rviz"
EKF = Path(__file__).resolve().parents[2]/"src/tmr_sim/config/ekf.yaml"


def geometry():
    """Read only mounting transforms and scan dimensions. No measured ranges or commands."""
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(REFERENCE/"bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    topics = {"/tf_static": TFMessage, "/c1_map/scan": LaserScan}
    reader.set_filter(rosbag2_py.StorageFilter(topics=list(topics)))
    found = {}
    while reader.has_next() and len(found) < len(topics):
        topic, buf, _ = reader.read_next()
        found[topic] = deserialize_message(buf, topics[topic])
    transforms = found["/tf_static"].transforms
    scan = found["/c1_map/scan"]
    require(scan.header.frame_id == "c1_live_laser" and len(scan.ranges) == 720
            and all("map" not in (tr.header.frame_id, tr.child_frame_id) for tr in transforms),
            "unexpected sensor reference")
    scan.intensities = []
    scan.ranges = []
    return transforms, scan


class Model:
    """Ideal signed encoder increments drive wheel odometry, yaw rate and ray origins."""

    def __init__(self, node, room, origin, host):
        self.node, self.room, self.host = node, room, host
        self.origin = np.array([origin["x"], origin["y"], origin["yaw"]])
        self.model = WheelOdometry()
        self.trace = []
        self.prev = [0, 0]
        self.pubs = {k: node.create_publisher(cls, topic, 4)
                     for k, (cls, topic, _) in INPUTS.items() if k != "odom"}
        transforms, self.scan = geometry()
        self.mount = mount({tr.child_frame_id: tr for tr in transforms})
        self.static = StaticTransformBroadcaster(node)
        self.static.sendTransform(transforms)
        self.angles = self.scan.angle_min + np.arange(720)*self.scan.angle_increment
        h, w = room.grid.shape
        self.radii = np.arange(.05, math.hypot(h, w)*room.step, room.step/2)
        self.timer = node.create_timer(.1, self.publish)

    def ranges(self, pose):
        center = compose(pose, [*self.mount[0], self.mount[1]])
        theta = center[2] + self.angles
        h, w = self.room.grid.shape
        x, y = (center[:2]-self.room.origin)/self.room.step
        r = self.radii/self.room.step
        i = np.floor(x + np.cos(theta)[:, None]*r).astype(int)
        j = np.floor(y + np.sin(theta)[:, None]*r).astype(int)
        inside = (i >= 0) & (i < w) & (j >= 0) & (j < h)
        hits = inside & (self.room.grid[j.clip(0, h-1), i.clip(0, w-1)] == 0)
        return np.where(hits.any(axis=1), self.radii[hits.argmax(axis=1)], np.inf)

    def publish(self):
        ts = self.node.get_clock().now().to_msg()
        counts = self.host.encoder.copy()
        dl, dr = (a-b for a, b in zip(counts, self.prev))
        self.prev = counts
        odom, _, _ = self.model.update(dl, dr, .1, ts)
        odom.twist.covariance[0] = BENCH_VX_STD**2
        self.pubs["wheel"].publish(odom)
        imu = gyro_message((0, 0, round(1000*odom.twist.twist.angular.z)), ts)
        for i in (0, 4, 8):
            imu.angular_velocity_covariance[i] = BENCH_GYRO_STD**2
        self.pubs["imu"].publish(imu)
        body = compose(self.origin, [self.model.x, self.model.y, self.model.yaw])
        self.trace.append([stamp(odom), *counts, *body])
        self.scan.header.stamp = ts
        self.scan.ranges = self.ranges(body).tolist()
        self.pubs["scan"].publish(self.scan)


PURSUIT = ("pursuit", "pursuit15", "pursuit45")


def controller_config(case):
    cfg = yaml.safe_load((TRAVEL/"precise_30mm.yaml").read_text())
    server = cfg["controller_server"]["ros__parameters"]
    if case in PURSUIT:
        server["FollowPath"] = yaml.safe_load(Path(__file__).with_name("room_pursuit.yaml").read_text())
        if case in ("pursuit15", "pursuit45"):
            server["general_goal_checker"]["xy_goal_tolerance"] = .015
        if case == "pursuit45":
            server["FollowPath"]["lookahead_dist"] = .45
    elif case in ("angle", "weight"):
        critic = server["FollowPath"]["PathAngleCritic"]
        critic.update(threshold_to_consider=.05, max_angle_to_furthest=.1)
        if case == "weight":
            critic["cost_weight"] = 4.0
    else:
        raise ValueError("unknown controller candidate")
    return cfg


def navigator_config(case, out):
    """Only the PC 45 cm candidate waits two 20 Hz periods for the cancel result."""
    if case != "pursuit45":
        return None
    params = yaml.safe_load((NAV/"navigator.yaml").read_text())
    params["bt_navigator"]["ros__parameters"]["default_cancel_timeout"] = 100
    path = out/"candidate"/"navigator.yaml"
    path.write_text(yaml.safe_dump(params))
    return path


def initial_pose(ref, case, yaw_offset_deg):
    """Rotate the simulated chassis and AMCL seed together about the same point."""
    require(type(yaw_offset_deg) is int and -180 <= yaw_offset_deg <= 180
            and (not yaw_offset_deg or case in ("weight", *PURSUIT)), "invalid heading experiment")
    if case == "baseline":
        x, y, angle = goal(0)
        return dict(x=x, y=y, yaw=math.radians(angle), z=0.)
    start = ref["initial_pose"].copy()
    start["yaw"] += math.radians(yaw_offset_deg)
    return start


def interruption(case, cut):
    """Historical cases keep their controller. New comparisons can cut one input."""
    if not cut:
        return {"cancel": "cancel", "loss": "scan"}.get(case)
    require(case in PURSUIT and cut in ("cancel", *INPUTS), "invalid interruption")
    return cut


def execute(node, stack, host, case, out, yaw_offset_deg, interrupt):
    room = Room()
    ref = json.loads((REFERENCE/"preview.json").read_text())
    require(room.digest == ref["map_sha256"] and goal() == ref["goal_xy_yaw_deg"],
            "reference map or goal changed")
    config = yaml.safe_load(CONFIG.read_text())
    origin = initial_pose(ref, case, yaw_offset_deg)
    config["amcl"]["ros__parameters"]["initial_pose"] = origin
    params = out/"amcl.yaml"
    params.write_text(yaml.safe_dump(config))
    model = Model(node, room, origin, host)
    maps, plans, poses = [], [], []
    durable = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    node.create_subscription(OccupancyGrid, "/map", maps.append, durable)
    node.create_subscription(Route, "/plan", plans.append, 10)
    # Match Jazzy AMCL and the stationary preview. A stationary pose may be published only once.
    node.create_subscription(PoseWithCovarianceStamped, "/amcl_pose", poses.append, durable)
    watch = Costmaps(node, room, "c1")
    history = {k: [] for k in INPUTS}

    def observe(key):
        def sensor(msg):
            require(msg.header.frame_id == INPUTS[key][2], "wrong frame for "+key)
            if key in ("wheel", "odom"):
                require(msg.child_frame_id == "base_footprint", "wrong odometry child")
            history[key].append(stamp(msg))
            if cut and key == interrupt:
                return  # Only the executor loses this input. Nav2 still runs.
            host.adapter.sensors.observe(key, stamp(msg))
        return sensor

    cut = False
    for key, (cls, topic, _) in INPUTS.items():
        node.create_subscription(cls, topic, observe(key), 10)
    host.adapter.subscribe(node, SMOOTH, use_header=False)
    action = ActionClient(node, NavigateToPose, "/navigate_to_pose")
    stack.callback(action.destroy)
    controller = None
    if case in ("angle", "weight", *PURSUIT):
        controller = out/"candidate"/"precise_30mm.yaml"
        controller.parent.mkdir()
        controller.write_text(yaml.safe_dump(controller_config(case)))
    launch = bringup(stack, out, system=True, costmaps="c1", controller=controller,
                     navigator=navigator_config(case, out))
    ekf = yaml.safe_load(EKF.read_text())
    ekf["ekf_filter_node"]["ros__parameters"].update(
        use_sim_time=False, odom0="/wheel/odom", publish_tf=True, predict_to_current_time=True)
    (out/"ekf.yaml").write_text(yaml.safe_dump(ekf))
    launch("robot_localization", "ekf_node", "-r", "__node:=ekf_filter_node",
           "--params-file", str(out/"ekf.yaml"),
           "-r", "odometry/filtered:=/odom")
    stack.enter_context(background(["ros2", "launch", "nav2_bringup", "localization_launch.py",
                                    "autostart:=True", "use_sim_time:=False", "use_composition:=False",
                                    "map:="+str(room.yaml), "params_file:="+str(params)],
                                   out/"localization.log"))
    spin(node, 15., lambda: maps and poses)
    require(maps, "map unavailable")
    require(poses, "AMCL pose unavailable")
    validate_grid(maps[-1], room)
    activate(launch)

    def ready():
        return (action.server_is_ready() and watch.ready(time.time_ns())
                and "Managed nodes are active" in (out/"lifecycle_manager.log").read_text())

    spin(node, 16., ready)
    require(ready() and not node.count_publishers("/clock")
            and all(node.count_publishers(topic) == 1 for _, topic, _ in INPUTS.values()),
            "motion graph not ready")
    check_graph(node)
    host.log.update(case=case, map_sha256=room.digest, target=goal(), origin=origin,
                    headers=history, model=model.trace, yaw_offset_deg=yaw_offset_deg, interrupt=interrupt)
    watch.capture(out, time.time_ns(), host.log)
    def feedback(msg):
        pose = msg.feedback.current_pose
        host.log["navigation"].append([stamp(pose), pose.pose.position.x, pose.pose.position.y,
                                       msg.feedback.distance_remaining])

    host.log["navigation"] = []
    sent = action.send_goal_async(request(goal()), feedback_callback=feedback)
    spin(node, 3., sent.done)
    require(sent.done() and sent.result().accepted, "goal not accepted")
    handle = sent.result()
    host.start(handle)
    deadline = time.monotonic()+25
    try:
        while time.monotonic() < deadline and not (host.motion.complete and "after_close" in host.log):
            rclpy.spin_once(node, timeout_sec=.003)
            if interrupt and not cut and min(host.encoder) >= 700:
                cut = True
                host.log["cut_ns"] = time.time_ns()
                host.poll(cancel=interrupt == "cancel")
            else:
                host.poll()
        require(host.motion.complete and "after_close" in host.log, "session incomplete")
        # Continue advancing the hosts after closing the socket. A timer or
        # delayed SET must not re-enable the mock PWM.
        observed = host.tick + 600
        while host.tick < observed:
            rclpy.spin_once(node, timeout_sec=.003)
            host.poll()
        check_graph(node)
        require(plans and plans[0].poses and plans[0].header.frame_id == "map", "missing route")
        host.log["path"] = [[p.pose.position.x, p.pose.position.y] for p in plans[0].poses]
        reply = host.adapter.result.result()
        host.log.update(result=[reply.status, reply.result.error_code],
                        message=reply.result.error_msg, outcome=host.motion.outcome,
                        canceled=host.motion.cancel_rpc is not None, amcl_updates=len(poses),
                        arrived=host.motion.arrived, error_m=math.dist(model.trace[-1][3:5], goal()[:2]))
    finally:
        if not host.pc.cause and not host.motion.failed:
            host.motion.poll(cancel=True)


def run(host, case, out, *, yaw_offset_deg=0, cut=None):
    require(case in ("reference", "baseline", "angle", "weight", "cancel", "loss", *PURSUIT), "unexpected scenario")
    interrupt = interruption(case, cut)
    check_local(os.environ)
    require(__debug__ and all(os.getenv(k) == v for k, v in UDP.items()), "use local_dds.py")
    require(not subprocess.check_output(["ros2", "node", "list", "--no-daemon"]).strip(),
            "use a separate empty domain")
    out.mkdir(parents=True)
    host.path = out/"session.json"
    rclpy.init(args=[])
    node = rclpy.create_node("tmr_motion_pc")
    try:
        with ExitStack() as stack:
            execute(node, stack, host, case, out, yaw_offset_deg, interrupt)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
        host.save()
