"""One accepted Nav2 action and its velocity subscription, on a single PC executor.

No goal submission, robot socket or automatic re-arm. The caller owns the transport.
Call poll() between receives, including when no ROS messages arrive. Pass every
DV1 reply through poll(view). A returned frame must be handled before the next call.
"""
import time
from uuid import UUID

from drive_converter import VALID_MS
from nav2_goal_session import GoalSession
from ros2_drive import stamped

NS_PER_MS = 1_000_000
# action_msgs/GoalStatus. Keep the file replayable without starting ROS.
CANCELING, SUCCEEDED, CANCELED, ABORTED = 3, 4, 5, 6


def velocity_sample(message, info):
    """Use the original header or, for plain Twist, the DDS writer's system time."""
    if hasattr(message, "header"):
        ns = message.header.stamp.nanosec
        if not 0 <= ns < 1_000_000_000:
            raise ValueError("invalid TwistStamped time")
        return stamped(message)
    v = message.linear
    w = message.angular
    return info["source_timestamp"], (v.x, v.y, v.z, w.x, w.y, w.z)


class Nav2Input:
    def __init__(self, plan, *, sensors, clock=time.time_ns):
        self.sensors = sensors
        self.pc = GoalSession(plan)
        self.clock = clock
        self.handle = self.result = self.reason = None
        self.started = self.latest = self.now = 0
        self.node = self.subscription = self.writer = None

    def subscribe(self, node, topic, *, use_header):
        """Use a dedicated Nav2 smoother output. Do not take a shared teleop topic."""
        from geometry_msgs.msg import Twist, TwistStamped
        from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy

        if (self.subscription is not None or self.started
                or node.get_parameter("use_sim_time").value):
            raise ValueError("one system-clock subscription required before goal")
        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT,
                         durability=DurabilityPolicy.VOLATILE)
        self.subscription = node.create_subscription(
            TwistStamped if use_header else Twist, topic, self.velocity, qos)
        self.node = node

    def _single_writer(self):
        owners = self.node.get_publishers_info_by_topic(self.subscription.topic_name)
        if len(owners) != 1 or self.subscription.get_publisher_count() != 1:
            return None
        return bytes(owners[0].endpoint_gid) or None

    def accepted(self, handle, idle):
        """Bind the actual action result future to a single zero-speed DV1 start."""
        if self.result is not None or not handle.accepted or handle.status >= CANCELING:
            raise ValueError("expected a new accepted NavigateToPose goal")
        goal = UUID(bytes=bytes(handle.goal_id.uuid))
        if not goal.int:
            raise ValueError("missing goal id")
        if self.subscription is not None:
            self.writer = self._single_writer()
            if self.writer is None:
                raise ValueError("expected one velocity publisher")
        self.handle = handle
        self.result = handle.get_result_async()
        self.now = self.clock()
        if self.result.done() or self.result.cancelled() or type(self.now) is not int or self.now <= 0:
            raise ValueError("goal already ended or clock unavailable")
        self.sensors.start()
        frame = self.pc.start(goal.hex, idle, self.now)
        self.started = self.latest = self.now
        return frame

    def _check(self):
        """Check the action before consuming any queued velocity or state update."""
        if not self.started or self.pc.cause or self.reason:
            return
        now = self.clock()
        if type(now) is not int or now < self.now:
            self.reason = "clock"
            return
        self.now = now
        if self.result.cancelled():
            self.reason = "result_unavailable"
        elif self.result.done():
            try:
                reply = self.result.result()
                if reply.status == SUCCEEDED and reply.result.error_code == 0:
                    self.reason = "succeeded"
                else:
                    self.reason = "cancel" if reply.status == CANCELED else "failed"
            except Exception:
                # A cancelled or failed result future cannot grant motion.
                self.reason = "result_unavailable"
        elif self.handle.status in (CANCELING, CANCELED):
            self.reason = "cancel"
        elif self.handle.status in (SUCCEEDED, ABORTED):
            # The terminal status can arrive before the result service reply.
            # Stop immediately, but do not claim a successful action from status alone.
            self.reason = "terminal_status"
        elif now - self.latest >= VALID_MS * NS_PER_MS:
            self.reason = "input_expired"
        elif self.subscription is not None and self._single_writer() != self.writer:
            self.reason = "publisher_changed"
        else:
            self.reason = self.sensors.check()

    def velocity(self, message, info):
        self._check()
        if not self.started or self.reason or self.pc.cause:
            return
        try:
            stamp, values = velocity_sample(message, info)
            if type(stamp) is not int or not 0 < stamp <= self.now:
                raise ValueError("missing or future sample time")
            if stamp <= self.latest:
                return  # Queued before acceptance, duplicate or reordered. No renewal.
            if self.pc.offer(self.pc.goal, stamp, values):
                self.latest = stamp
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            self.reason = "invalid_input"

    def cancel(self):
        """The owner must consume RELEASE before calling cancel_goal_async()."""
        if self.started and not self.pc.cause:
            self.reason = self.reason or "cancel"
            return self.pc.stop(self.pc.goal, self.reason)

    def poll(self, view=None):
        if not self.started or self.pc.drive.finished:
            return None
        self._check()
        if self.reason and not self.pc.cause:
            # A simultaneous ACK still belongs to the prior frame. Do not allow
            # it to flush an earlier Twist or acknowledge an unsent RELEASE.
            self.pc.pending = None
            if view is not None:
                self.pc.receive(view, self.now)
            return self.pc.stop(self.pc.goal, self.reason)
        if view is not None:
            return self.pc.receive(view, self.now)
