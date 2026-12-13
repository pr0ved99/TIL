"""Receive wheel + gyro status for a single continuous Wi-Fi odometry run."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import ipaddress
import json
import math
import os
from pathlib import Path
import sys
import time
import zlib

from local_dds import check_local
from tcp_rx import ReceiveProbe
from wheel_odom import WheelOdometry
from wifi_replay import messages
from wifi_samples import HOLD_MS, Receiver


def pc_time_ns(row):
    stamp = datetime.fromisoformat(row["pc_time"])
    if stamp.tzinfo is None:
        raise ValueError("PC time needs an explicit timezone")
    return round(stamp.timestamp() * 1e9)


class Motion:
    """Both sensors must stay current. Restart the entire EKF run after a break."""

    def __init__(self):
        self.rx = Receiver()
        self.model = WheelOdometry()
        self.origin_ns = self.origin_ms = self.offset = None
        self.last_stamp = {}
        self.updated = {}
        self.max_idle = {"wheel": 0, "gyro": 0}
        self.stats = {"wheel": Counter(), "gyro": Counter()}
        self.failed = False
        self.resume_ns = 0

    def _expired(self, elapsed_ms):
        return [name for name, last in self.updated.items() if elapsed_ms - last > HOLD_MS]

    def output_ready(self, elapsed_ms):
        # A repeated status packet proves transport activity, never a fresh observation.
        # Suspend both pose outputs at the sensor deadline. Stop the run on full silence.
        if self.failed or (self.rx.pc is not None and elapsed_ms - self.rx.pc > HOLD_MS):
            self.watchdog(elapsed_ms)
        return not self._expired(elapsed_ms)

    def watchdog(self, elapsed_ms):
        # Terminal failure: silence or an overdue sensor still missing on the next frame.
        if self.failed:
            raise ValueError("Run ended. Start a new receiver and EKF.")
        expired = self._expired(elapsed_ms)
        if expired:
            self.failed = True
            raise ValueError(f"{expired[0]} not updated within {HOLD_MS} ms")

    def process(self, row, now_ns):
        try:
            return self._convert(row, now_ns)
        except (KeyError, TypeError, ValueError, OverflowError):
            self.failed = True
            raise

    def _convert(self, row, now_ns):
        elapsed, s = row["elapsed_ms"], row["status"]
        if type(elapsed) not in (int, float) or not math.isfinite(elapsed):
            raise ValueError("Invalid monotonic timestamp")
        # Check transport silence before rx.feed() advances the PC timestamp.
        self.output_ready(elapsed)
        expired = self._expired(elapsed)
        pc_ns = pc_time_ns(row)
        if self.origin_ns is None:
            self.origin_ns, self.origin_ms = pc_ns, elapsed
        if abs((pc_ns - self.origin_ns) / 1e6 - (elapsed - self.origin_ms)) > 25:
            raise ValueError("PC wall clock step")
        if not -2 <= (now_ns - pc_ns) / 1e6 <= HOLD_MS:
            raise ValueError("PC timestamp outside receive window")

        # Count changes after a key release still measure rotation. Neither the
        # command nor the ARM state determines wheel speed or gyro direction.
        rx = self.rx
        wheel, gyro = rx.feed(elapsed, s)
        if rx.epoch != 1:
            raise ValueError("Controller restart or STM clock rollback")
        streams = (("wheel", wheel), ("gyro", gyro))
        for name, decision in streams:
            if decision.reason not in ("baseline", "repeat", "publish"):
                raise ValueError(f"{name}: {decision.reason}")
            # The late frame must contain the very next STM sample. Receiver also
            # checks sequence, sample time and age. Never bridge missing increments.
            if name in expired and decision.reason != "publish":
                self.watchdog(elapsed)
            if decision.reason == "baseline" and name in self.updated:
                raise ValueError(f"{name} lost continuity")

        # Same short-run clock projection as the stationary bench. ESP uptime
        # bounds STM time, then the smallest observed PC offset removes jitter.
        upper = min(rx.up - s["stm_age_ms"] - rx.stm,
                    rx.up - s["gyro"]["age_ms"] - gyro.sample.ms)
        self.offset = upper if self.offset is None else min(upper, self.offset)
        pending = []
        for name, decision in streams:
            self.stats[name][decision.reason] += 1
            if decision.reason == "repeat":
                continue
            ns = self.origin_ns + round(
                (decision.sample.ms + self.offset + rx.floor - self.origin_ms) * 1e6)
            if not -2 <= (now_ns - ns) / 1e6 <= HOLD_MS or ns <= self.last_stamp.get(name, 0):
                raise ValueError(f"{name} projected time outside window or out of order")
            self.last_stamp[name] = ns
            if name in self.updated:
                self.max_idle[name] = max(self.max_idle[name], elapsed - self.updated[name])
            self.updated[name] = elapsed
            if decision.reason == "publish":
                pending.append((name, decision, ns))

        if expired:
            # Do not release a prediction queued during the pause.
            self.resume_ns = now_ns
        # Only mutate the odometry model once both observations pass validation.
        return [item for args in pending for item in messages(self.model, *args)]

    def report(self):
        return dict(decisions=self.stats, hold_ms=HOLD_MS,
                    max_update_gap_ms={k: round(v, 3) for k, v in self.max_idle.items()},
                    delta_counts=[self.model.left_count, self.model.right_count],
                    centre_distance_m=round(self.model.centre_distance, 6))


def offline(path):
    run = Motion()
    with gzip.open(path, "rt") as src:
        for row in map(json.loads, src):
            if "status" in row:
                run.process(row, pc_time_ns(row))
    if not all(counter["publish"] for counter in run.stats.values()):
        raise ValueError("No complete wheel/gyro run")
    return run.report()


def address(path):
    # A private address file keeps the router assignment out of the repository.
    raw = path.read_text().strip()
    host, sep, port = raw.partition(":")
    ip = ipaddress.IPv4Address(host)
    if sep:
        # Explicit ports are for the local recording simulator only.
        if host != "127.0.0.1" or not port.isdecimal() or not 1024 <= int(port) <= 65535:
            raise ValueError("Invalid local replay address")
        return f"ws://127.0.0.1:{int(port)}/ws"
    local = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    if not any(ip in ipaddress.ip_network(net) for net in local):
        raise ValueError("Expected the configured ESP32 LAN address")
    return f"ws://{ip}/ws"


def relay_pose(node, run, elapsed):
    """Gate both outputs on sensor freshness, independent of launch shutdown latency."""
    from geometry_msgs.msg import TransformStamped
    from nav_msgs.msg import Odometry
    from tf2_ros import TransformBroadcaster

    odom = node.create_publisher(Odometry, "/odom", 10)
    broadcaster = TransformBroadcaster(node)

    def publish(estimate):
        if not run.output_ready(elapsed()):
            return
        if not all(stream["publish"] for stream in run.stats.values()):
            return
        stamp = estimate.header.stamp
        if stamp.sec * 10**9 + stamp.nanosec < run.resume_ns:
            return
        if (estimate.header.frame_id, estimate.child_frame_id) != ("odom", "base_footprint"):
            raise ValueError("Unexpected EKF frames")
        tf = TransformStamped(header=estimate.header, child_frame_id=estimate.child_frame_id)
        pose = estimate.pose.pose
        tf.transform.translation.x = pose.position.x
        tf.transform.translation.y = pose.position.y
        tf.transform.translation.z = pose.position.z
        tf.transform.rotation = pose.orientation
        odom.publish(estimate)
        broadcaster.sendTransform(tf)

    node.create_subscription(Odometry, "/tmr_motion/estimate", publish, 10)


class CaptureTiming:
    """Keep the longest GLib scheduling gap and WS activity between two status callbacks."""
    def __init__(self, now):
        self.last = now
        self.peak = self.ticks = self.control = 0

    def tick(self, now):
        self.peak = max(self.peak, now - self.last)
        self.last = now
        self.ticks += 1

    def sample(self, now):
        # Include the trailing interval even if a waiting message ran before the next timer.
        peak = max(self.peak, now - self.last)
        result = dict(max_loop_gap_ms=peak / 1e6, ticks=self.ticks, control_frames=self.control)
        self.last = now
        self.peak = self.ticks = self.control = 0
        return result


def receive(url, node, publishers, log):
    """Open one status subscription. No application frames or reconnect attempts."""
    import gi
    gi.require_version("Soup", "3.0")
    from gi.repository import GLib, Gio, Soup
    import rclpy

    # With no node, this is a raw recorder only. A separate ROS process can
    # follow the flushed file and still terminate on the first unsafe sample.
    run = Motion() if node is not None else None
    loop = GLib.MainLoop()
    session = Soup.Session(proxy_resolver=Gio.SimpleProxyResolver.new(None, None))
    request = Soup.Message.new("GET", url)
    request.set_flags(Soup.MessageFlags.NO_REDIRECT)
    cancel = Gio.Cancellable()
    probe = ReceiveProbe()
    if node is None:
        def network_event(_msg, event, stream):
            if event == Gio.SocketClientEvent.CONNECTED and isinstance(stream, Gio.SocketConnection):
                probe.attach(stream.get_socket().get_fd())
        request.connect("network-event", network_event)
    opened = time.monotonic_ns()
    timing = CaptureTiming(opened) if run is None else None
    socket = failure = None

    def elapsed():
        return (time.monotonic_ns() - opened) / 1e6

    if run is not None:
        relay_pose(node, run, elapsed)

    def stop(reason):
        nonlocal failure
        if failure is None:
            failure = reason
        loop.quit()

    def status(ws, kind, payload):
        # GI callbacks cannot propagate exceptions back through the event loop.
        try:
            if kind != Soup.WebsocketDataType.TEXT or payload.get_size() > 4096:
                raise ValueError("Invalid WebSocket status frame")
            now = time.monotonic_ns()
            row = dict(elapsed_ms=(now - opened) / 1e6, pc_time=datetime.now(timezone.utc).isoformat())
            if run is None:
                row["monotonic_ns"] = now
            body = json.loads(payload.get_data())
            if not isinstance(body, dict):
                raise ValueError("Invalid status object")
            if body.get("kind") == "control_state":
                if timing is not None:
                    timing.control += 1
                return
            if timing is not None:
                row["capture_timing"] = timing.sample(now)
                row["tcp_rx"] = probe.sample()
            row["status"] = body
            if log is not None:
                log.write(json.dumps(row, separators=(",", ":")) + "\n")
                # Let the operator inspect recent status locally without a third HTTP session.
                log.flush()
            if run is not None and failure is None:
                for topic, msg in run.process(row, node.get_clock().now().nanoseconds):
                    publishers[topic].publish(msg)
        except Exception as exc:
            stop(f"status rejected: {exc}")

    def connected(client, result):
        nonlocal socket
        try:
            socket = client.websocket_connect_finish(result)
            socket.set_max_incoming_payload_size(4096)
            socket.connect("closed", lambda *_: stop("WebSocket closed"))
            socket.connect("error", lambda *_: stop("WebSocket error"))
            socket.connect("message", status)
        except Exception as exc:
            stop(f"WebSocket setup failed ({type(exc).__name__})")

    def tick():
        try:
            if run is None:
                timing.tick(time.monotonic_ns())
                probe.read()
                if socket is None and elapsed() > 5000:
                    stop("No WebSocket in 5 seconds")
            elif not rclpy.ok():
                loop.quit()
            elif not run.updated and elapsed() > 5000:
                stop("No initial telemetry in 5 seconds")
            else:
                run.output_ready(elapsed())
                rclpy.spin_once(node, timeout_sec=0)
        except Exception as exc:
            stop(str(exc))
        return True

    timer = GLib.timeout_add(5, tick)
    try:
        session.websocket_connect_async(request, None, None, GLib.PRIORITY_DEFAULT,
                                        cancel, connected)
        loop.run()
    finally:
        GLib.source_remove(timer)
        probe.close()
        cancel.cancel()
        if socket and socket.get_state() == Soup.WebsocketState.OPEN:
            socket.close(1000, None)
        session.abort()
        if run is not None:
            print(json.dumps(run.report()), flush=True)
    if failure:
        raise RuntimeError(failure)


def follow(path, node, publishers):
    """Follow a new local capture from byte zero. Never reconnect or skip ahead."""
    import rclpy

    if path.exists():
        raise ValueError("Use a new capture path, then start the recorder after the reader")
    run = Motion()
    inflater = zlib.decompressobj(31)
    pending = b""
    origin = None

    def elapsed():
        return (time.monotonic_ns() - origin) / 1e6 if origin is not None else 0

    relay_pose(node, run, elapsed)
    print("Waiting for new raw capture", flush=True)
    deadline = time.monotonic() + 30
    while rclpy.ok() and not path.exists():
        if time.monotonic() > deadline:
            raise RuntimeError("No raw file in 30 seconds")
        rclpy.spin_once(node, timeout_sec=.01)
    if not rclpy.ok():
        return
    with path.open("rb") as raw:
        deadline = time.monotonic() + 5
        while rclpy.ok():
            if origin is None and time.monotonic() > deadline:
                raise RuntimeError("No initial telemetry in 5 seconds")
            run.output_ready(elapsed())
            chunk = raw.read(16384)
            if chunk:
                pending += inflater.decompress(chunk)
                *lines, pending = pending.split(b"\n")
                if len(pending)>16384:
                    raise ValueError("Oversized raw record")
                for line in lines:
                    row = json.loads(line)
                    # Use the recorder's monotonic clock, including disk and
                    # scheduler delay. Reading an old frame cannot refresh it.
                    base = row["monotonic_ns"] - round(row["elapsed_ms"] * 1e6)
                    if origin is None:
                        origin = base
                    if base != origin or not 0 <= elapsed()-row["elapsed_ms"] <= HOLD_MS:
                        raise ValueError("Invalid raw clock or delayed reader")
                    for topic, msg in run.process(row, node.get_clock().now().nanoseconds):
                        publishers[topic].publish(msg)
                if inflater.eof:
                    raise RuntimeError("Raw capture ended")
            rclpy.spin_once(node, timeout_sec=.003)


def live(url, log, follow_path=None):
    import rclpy
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import Imu, JointState

    check_local(os.environ)
    rclpy.init(args=[])
    node = rclpy.create_node("tmr_wifi_motion")
    try:
        topics = {"/wheel/odom": Odometry, "/imu/data": Imu, "/joint_states": JointState}
        pubs = {name: node.create_publisher(cls, name, 10) for name, cls in topics.items()}
        deadline = time.monotonic() + 10
        # A running rosbag recorder can subscribe before the EKF is ready.
        required = {"/wheel/odom": "ekf_filter_node", "/imu/data": "ekf_filter_node",
                    "/joint_states": "robot_state_publisher"}
        while not all(pubs[topic].get_subscription_count() and
                      any(sub.node_name == consumer
                          for sub in node.get_subscriptions_info_by_topic(topic))
                      for topic, consumer in required.items()):
            if time.monotonic() >= deadline:
                raise RuntimeError("Missing EKF or robot_state_publisher subscriptions")
            rclpy.spin_once(node, timeout_sec=0.05)
        if follow_path is None:
            receive(url, node, pubs, log)
        else:
            follow(follow_path, node, pubs)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--dry-run", type=Path, help="Read a stored .ndjson.gz without publishing")
    modes.add_argument("--host-file", type=Path, help="Local file containing the ESP32 IPv4 address")
    modes.add_argument("--follow-log", type=Path, help="Wait for a new same-PC raw capture")
    parser.add_argument("--capture-only", action="store_true",
                        help="Save raw status until interrupted or disconnected, without ROS output")
    parser.add_argument("--log", type=Path, help="New .ndjson.gz file for received status")
    args = parser.parse_args()
    if args.capture_only and not (args.host_file and args.log):
        parser.error("--capture-only needs --host-file and --log")
    if args.follow_log and args.log:
        parser.error("--follow-log cannot write a log")
    try:
        if args.dry_run:
            print(json.dumps(offline(args.dry_run), indent=2))
        elif args.follow_log:
            live(None, None, args.follow_log)
        else:
            target = address(args.host_file)
            if args.log:
                with gzip.open(args.log, "xt") as output:
                    if args.capture_only:
                        receive(target, None, None, output)
                    else:
                        live(target, output)
            else:
                live(target, None)
    except KeyboardInterrupt:
        pass
    except (KeyError, TypeError, ValueError, RuntimeError, OSError, zlib.error) as err:
        sys.exit(f"Motion receiver stopped: {err}")
