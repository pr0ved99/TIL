"""Run ROOM-02 Nav2 on a stationary MCAP. DV1 output stays in memory."""
import argparse
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import yaml

from ament_index_python.packages import get_package_prefix
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import OccupancyGrid, Odometry, Path as Route
import numpy as np
import rclpy
from rclpy.action import ActionClient
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import Imu, LaserScan

from goal60 import goal
from room_costmaps import Costmaps, layer_config
from nav2_input import ABORTED, CANCELED, Nav2Input
from nav2_sensors import LIMIT_NS, Nav2Sensors

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"room_localization"))
from room_data import LOG, SEED, Room, require, sensor_bag, stamp, transform, yaw
from replay_room import UDP, background, check_local, spin, seed_config, validate_grid

ARCHIVE = LOG/"2026-12-14_sensor_link_24/run01/bag"
TRAVEL = LOG/"2027-01-02_nav2_travel/travel"
NAV = LOG/"2026-12-14_sensor_link_29"
SMOOTHER = LOG/"2026-12-14_sensor_link_27/inputs/smoother.yaml"
RAW = "/tmr_preview/controller"
SMOOTH = "/tmr_preview/smoothed"


def system_config(original, out):
    """Set both server and nested costmap clocks without changing saved YAML."""
    data = yaml.safe_load(original.read_text())

    def visit(obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key == "use_sim_time":
                    obj[key] = False
                else:
                    visit(value)
        elif isinstance(obj, list):
            for value in obj:
                visit(value)
    visit(data)
    result = out/original.name
    result.write_text(yaml.safe_dump(data, sort_keys=False))
    return result


def bringup(stack, out, *, system=False, costmaps=None, controller=None, navigator=None):
    def config(path):
        if system:
            path = system_config(path, out)
        if costmaps == "c1" and path.name in ("planner.yaml", "precise_30mm.yaml"):
            path = layer_config(path, out)
        return str(path)

    def launch(package, exe, *args):
        program = Path(get_package_prefix(package))/"lib"/package/exe
        use_sim = "false" if system else "true"
        cmd = [str(program), "--ros-args", "-p", "use_sim_time:="+use_sim, *args]
        return stack.enter_context(background(cmd, out/(exe+".log")))

    launch("nav2_controller", "controller_server", "--params-file", config(controller or TRAVEL/"precise_30mm.yaml"),
           "-r", "cmd_vel:="+RAW)
    launch("nav2_velocity_smoother", "velocity_smoother", "--params-file", config(SMOOTHER),
           "-r", "cmd_vel:="+RAW, "-r", "cmd_vel_smoothed:="+SMOOTH)
    launch("nav2_planner", "planner_server", "--params-file", config(NAV/"planner.yaml"))
    launch("nav2_bt_navigator", "bt_navigator", "--params-file", config(navigator or NAV/"navigator.yaml"),
           "-p", "default_nav_to_pose_bt_xml:="+str(NAV/"tree.xml"))
    return launch


def activate(launch):
    managed = "[planner_server,controller_server,velocity_smoother,bt_navigator]"
    launch("nav2_lifecycle_manager", "lifecycle_manager", "-p", "autostart:=true",
           "-p", "node_names:="+managed)


def request(target):
    msg = NavigateToPose.Goal()
    msg.pose.header.frame_id = "map"
    x, y, degrees = target
    pose = msg.pose.pose
    pose.position.x, pose.position.y = x, y
    pose.orientation.z = math.sin(math.radians(degrees)/2)
    pose.orientation.w = math.cos(math.radians(degrees)/2)
    return msg


def check_graph(node):
    for topic, writer, reader in [(RAW, "controller_server", "velocity_smoother"),
                                  (SMOOTH, "velocity_smoother", node.get_name())]:
        require([p.node_name for p in node.get_publishers_info_by_topic(topic)] == [writer]
                and [s.node_name for s in node.get_subscriptions_info_by_topic(topic)] == [reader],
                "unexpected preview endpoint on "+topic)
    require(not node.count_publishers("/cmd_vel"), "shared velocity output")


def collect(node, adapter, handle, fixture, output, observed):
    """Only the Nav2 action and Twist are live. Model immediate PC acknowledgments."""
    idle = fixture["idle"]
    link = fixture["views"][0][1]

    def ack():
        return adapter.poll(dict(kind="pv_ack", boot=idle["boot"], session=idle["session"],
                                 q=adapter.pc.drive.q, accepted=True))

    output["run"] = adapter.accepted(handle, idle)
    output["accepted_at"] = observed()
    release = ack()
    sets = output["sets"] = []
    end = time.monotonic()+2
    while not release and len(sets) < 10 and time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=.005)
        sample = adapter.pc.pending
        wire = adapter.poll(dict(link, k44=link["k44"]+len(sets)))
        if not wire:
            continue
        if wire.startswith("BV,RELEASE,"):
            release = wire
            break
        require(wire.startswith("BV,DV1_SET,") and sample, f"unexpected frame: {wire}")
        ns, velocity = sample
        sets.append(dict(offset_ns=ns-adapter.started, v=velocity[0], w=velocity[5],
                         frame=wire, observed_at=observed()))
        release = ack()
    output["release"] = release or adapter.cancel()
    output["released_at"] = observed()
    output["cause"] = adapter.pc.cause
    output["last_velocity_age_ns"] = adapter.now - adapter.latest
    require(output["release"] and output["release"].startswith("BV,RELEASE,"), "no cancel frame")


def run_action(node, adapter, action, fixture, summary, observed, poses, plans, watch=None):
    if watch:
        watch.sample("before", summary, spin)
    """Use the isolated velocity topics and synthetic peer in both preview modes."""
    check_graph(node)
    pose = poses[-1].pose.pose
    summary["pose_xy_yaw_deg"] = [pose.position.x, pose.position.y, math.degrees(yaw(pose.orientation))]
    summary["goal_xy_yaw_deg"] = goal()
    summary["distance_m"] = math.dist(summary["pose_xy_yaw_deg"][:2],
                                      summary["goal_xy_yaw_deg"][:2])
    summary["scan_ns"] = stamp(poses[-1])
    sent = action.send_goal_async(request(summary["goal_xy_yaw_deg"]))
    spin(node, 3., sent.done)
    require(sent.done() and sent.result().accepted, "goal not accepted")
    handle = sent.result()
    try:
        collect(node, adapter, handle, fixture, summary, observed)
    finally:
        if adapter.started and not adapter.pc.cause:
            adapter.cancel()
        # A planner rejection may finish the goal before we can request a cancel.
        terminal = handle.status == ABORTED or (adapter.result is not None and adapter.result.done())
        cancel = None if terminal else handle.cancel_goal_async()
        spin(node, 3., lambda: (cancel is None or cancel.done())
             and adapter.result is not None and adapter.result.done())
    require(adapter.result.done(), "missing action result")
    reply = adapter.result.result()
    require(adapter.poll() is None and adapter.pc.pending is None, "velocity after termination")
    ended = observed()
    check_graph(node)
    if watch:
        watch.sample("after", summary, spin)
    if reply.status == ABORTED:
        summary.update(status="ABORTED", aborted_at=ended,
                       error_code=reply.result.error_code, error_msg=reply.result.error_msg,
                       path_xy=[[p.pose.position.x, p.pose.position.y] for p in plans[0].poses]
                       if plans else [])
        if watch:
            (watch.out/"aborted.json").write_text(json.dumps(summary, allow_nan=False, indent=2)+"\n")
        raise ValueError(f"Nav2 ABORTED: {reply.result.error_code} {reply.result.error_msg}")
    require(cancel is not None and cancel.done() and cancel.result().return_code == 0
            and reply.status == CANCELED, "action cancel not confirmed")
    summary["canceled_at"] = ended
    require(plans and plans[0].header.frame_id == "map" and plans[0].poses, "missing map path")
    summary["path_xy"] = [[p.pose.position.x, p.pose.position.y] for p in plans[0].poses]
    require(math.dist(summary["path_xy"][-1], summary["goal_xy_yaw_deg"][:2]) < .001,
            "unexpected path endpoint")
    summary["status"] = "CANCELED"


def preview(node, room, config, filtered, out, summary, drop, costmaps=None):
    maps, poses, scans, odom, plans = [], [], [], [], []
    watch = Costmaps(node, room, costmaps) if costmaps else None
    playback_ns = 0
    # Playback clock messages arrive at 100 Hz and can trail a sensor by one tick.
    sensors = Nav2Sensors(lambda: playback_ns, replay_tick_ns=10_000_000)
    summary["drop_after_start"] = drop
    summary["ignored_updates"] = 0

    def observe(key, msg):
        value = stamp(msg)
        if key == "scan":
            scans.append(value)
        elif key == "odom":
            odom.append(value)
        # Fault injection is local to this PC consumer. Nav2 and EKF playback
        # still receive data so a fresh velocity alone cannot pass the test.
        if sensors.active and key == drop:
            summary["ignored_updates"] += 1
        else:
            sensors.observe(key, value)

    def clock(msg):
        nonlocal playback_ns
        playback_ns = msg.clock.sec*1_000_000_000 + msg.clock.nanosec

    def observed():
        # Latest callbacks at frame creation, not source stamps for the Twist.
        # The original DDS writer time remains the only velocity age input.
        return dict(playback_ns=playback_ns, **{k+"_ns": v for k, v in sensors.stamps.items()})

    node.create_subscription(Clock, "/clock", clock,
                             QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT))
    node.create_subscription(OccupancyGrid, "/map", maps.append,
                             QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(PoseWithCovarianceStamped, "/amcl_pose", poses.append,
                             QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(LaserScan, "/c1_map/scan", lambda m: observe("scan", m), 32)
    node.create_subscription(Odometry, "/odom", lambda m: observe("odom", m), 64)
    node.create_subscription(Odometry, "/wheel/odom", lambda m: observe("wheel", m), 64)
    node.create_subscription(Imu, "/imu/data", lambda m: observe("imu", m), 64)
    node.create_subscription(Route, "/plan", plans.append, 10)
    action = ActionClient(node, NavigateToPose, "/navigate_to_pose")
    fixture = json.loads((TRAVEL/"session.json").read_text())
    adapter = Nav2Input(fixture["ws"][0][1].split(",v=")[1], sensors=sensors)
    adapter.subscribe(node, SMOOTH, use_header=False)
    with ExitStack() as stack:
        local = ["ros2", "launch", "nav2_bringup", "localization_launch.py",
                 "autostart:=True", "use_sim_time:=True", "use_composition:=False",
                 "map:="+str(room.yaml), "params_file:="+str(config)]
        log = out/"localization.log"
        stack.enter_context(background(local, log))
        def localized():
            return (maps and node.count_subscribers("/c1_map/scan") >= 2
                    and "Managed nodes are active" in log.read_text())

        spin(node, 20., localized)
        require(localized(), "missing map or AMCL")
        validate_grid(maps[-1], room)
        launch = bringup(stack, out, costmaps=costmaps)
        cmd = ["ros2", "bag", "play", str(filtered), "--disable-keyboard-controls",
               "--clock", "100", "--delay", "1"]
        player = stack.enter_context(background(cmd, out/"play.log"))
        spin(node, 75., lambda: poses and odom and scans)
        require(poses and odom and scans, "missing localization, scan or odometry")
        # Keep the planners inactive across the bag clock jump. Wait for a
        # half second of scans after the first map-frame estimate.
        next_scan = scans[-1]
        spin(node, 2., lambda: scans[-1]-next_scan >= 500_000_000)
        require(scans[-1]-next_scan >= 500_000_000, "C1 stream stopped")
        activate(launch)

        def ready():
            return (action.server_is_ready() and
                    "Managed nodes are active" in (out/"lifecycle_manager.log").read_text())

        spin(node, 15., ready)
        require(ready() and playback_ns and node.count_publishers("/clock") == 1,
                "missing Nav2 or unique playback clock")
        if watch:
            # Compare equal replay windows, including warm-up after localization.
            spin(node, 9., lambda: playback_ns >= scans[0]+6_000_000_000 and watch.ready(playback_ns))
            watch.capture(out, playback_ns, summary)
        first_scan, first_odom = scans[-1], odom[-1]
        run_action(node, adapter, action, fixture, summary, observed, poses, plans, watch)
        require(summary["released_at"]["playback_ns"] > summary["accepted_at"]["playback_ns"],
                "playback clock did not advance")
        require(player.poll() is None and scans[-1] > first_scan and odom[-1] > first_odom,
                "recording stopped during preview")
        summary.update(scans=len(scans), odometry=len(odom), amcl_updates=len(poses))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--drop-after-start", choices=tuple(LIMIT_NS),
                        help="ignore one input at the PC adapter only, after DV1 start")
    parser.add_argument("--costmaps", choices=("static", "c1"))
    parser.add_argument("--bag", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    check_local(os.environ)
    require(__debug__ and all(os.getenv(k) == v for k, v in UDP.items()), "use local_dds.py")
    require(not subprocess.check_output(["ros2", "node", "list", "--no-daemon"]).strip(),
            "use a separate empty domain")
    args.out.mkdir(parents=True)
    room = Room()
    source = "/".join(args.bag.parts[-3:]) if args.bag == ARCHIVE else "local_mcap"
    summary = dict(mode="PC_ONLY", ack="synthetic", bag=source,
                   map_sha256=room.digest, seed_scans=SEED)
    with tempfile.TemporaryDirectory() as tmp:
        filtered = Path(tmp)/"filtered"
        times, poses, clouds, _, _ = sensor_bag(args.bag, filtered, include_odom=True,
                                                expected=982 if args.bag == ARCHIVE else None)
        summary["recorded_scans"] = len(times)
        require(np.isfinite(poses).all() and np.max(np.linalg.norm(poses[:, :2]-poses[0, :2], axis=1)) < .04
                and np.ptp(poses[:, 2]) < .05, "expected a stationary recording below AMCL update thresholds")
        config, _ = seed_config(room, poses, clouds, Path(tmp))
        rclpy.init(args=[])
        node = rclpy.create_node("tmr_room_preview")
        try:
            preview(node, room, config, filtered, args.out, summary, args.drop_after_start, args.costmaps)
        finally:
            node.destroy_node()
            rclpy.shutdown()
    index = int(np.searchsorted(times, summary["scan_ns"]))
    require(SEED <= index < len(times) and times[index] == summary["scan_ns"], "unmatched AMCL scan")
    x, y, angle = summary["pose_xy_yaw_deg"]
    summary["scan_xy"] = transform(clouds[index], [x, y, math.radians(angle)]).round(4).tolist()
    (args.out/"preview.json").write_text(json.dumps(summary, allow_nan=False, indent=2)+"\n")
    sets, cause = summary["sets"], summary["cause"]
    print(summary["pose_xy_yaw_deg"], len(summary["path_xy"]), len(sets), cause, summary["status"])
    require(any(s["v"] or s["w"] for s in sets), "no usable velocity series")
    if args.drop_after_start:
        key = args.drop_after_start
        require(cause == key + "_stale" and summary["ignored_updates"] > 0 and
                summary["accepted_at"][key+"_ns"] == summary["released_at"][key+"_ns"],
                "expected the selected input to expire")
    else:
        require(len(sets) == 10 and cause == "cancel", "preview ended early")


if __name__ == "__main__":
    main()
