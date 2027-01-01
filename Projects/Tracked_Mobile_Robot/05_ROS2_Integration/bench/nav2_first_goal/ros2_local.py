"""Private ROS 2 loop for manual DV1 checks. No robot connection."""

from collections import deque
import os
import uuid

from ros2_drive import stamped


def require(ok, why):
    if not ok:
        raise ValueError(why)


class LocalTwist:
    """Use a unique volatile topic. Both publisher and subscriber are local."""

    def __init__(self, name):
        import rclpy
        from geometry_msgs.msg import TwistStamped
        from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy

        require(
            os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") == "LOCALHOST"
            and not os.environ.get("ROS_STATIC_PEERS"),
            "use localhost discovery",
        )
        self.ros, self.msg = rclpy, TwistStamped
        rclpy.init(args=[])
        topic = f"/tmr_{name}_" + uuid.uuid4().hex
        qos = QoSProfile(
            depth=1,
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.VOLATILE,
        )
        self.source = rclpy.create_node(f"tmr_{name}_source")
        self.sink = rclpy.create_node(f"tmr_{name}_receiver")
        self.samples = deque(maxlen=1)
        self.pub = self.source.create_publisher(TwistStamped, topic, qos)
        self.sub = self.sink.create_subscription(
            TwistStamped, topic, lambda m: self.samples.append(stamped(m)), qos
        )

    def _exchange(self, yaw, *, linear=0.0):
        require(
            self.sub.get_publisher_count() == self.pub.get_subscription_count() == 1,
            "unexpected ROS graph",
        )
        msg = self.msg()
        msg.twist.linear.x = linear
        msg.twist.angular.z = yaw
        msg.header.stamp = self.source.get_clock().now().to_msg()
        self.samples.clear()
        self.pub.publish(msg)
        self.ros.spin_once(self.sink, timeout_sec=0.02)
        require(
            self.samples
            and self.samples[0] == stamped(msg)
            and self.samples[0][1] == (linear, 0.0, 0.0, 0.0, 0.0, yaw),
            "no matching TwistStamped",
        )
        return self.samples.popleft()

    def close(self):
        self.sink.destroy_node()
        self.source.destroy_node()
        self.ros.try_shutdown()
