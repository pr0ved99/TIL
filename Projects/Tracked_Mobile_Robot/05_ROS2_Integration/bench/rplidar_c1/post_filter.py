"""Remove returns inside the four post regions measured on the December C1 mount."""

import math

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


# Vehicle bearings are positive to the left. Forward is approximately laser -X.
POSTS_DEG_M = ((70, 0.078), (-70, 0.078), (127, 0.089), (-127, 0.089))
POST_RADIUS_M = 0.020
POST_CENTERS = [
    (distance * math.cos(math.pi + math.radians(bearing)),
     distance * math.sin(math.pi + math.radians(bearing)))
    for bearing, distance in POSTS_DEG_M
]
MAX_POST_RANGE_M = max(distance for _, distance in POSTS_DEG_M) + POST_RADIUS_M


class PostFilter(Node):
    def __init__(self):
        super().__init__("c1_post_filter")
        self.output = self.create_publisher(LaserScan, "/scan_filtered", qos_profile_sensor_data)
        self.create_subscription(LaserScan, "/scan", self.filter_scan, qos_profile_sensor_data)

    def filter_scan(self, scan):
        if scan.header.frame_id != "laser_frame":
            self.get_logger().warning("Expected laser_frame for this mount", throttle_duration_sec=10)
            return

        for index, distance in enumerate(scan.ranges):
            if not scan.range_min <= distance <= min(scan.range_max, MAX_POST_RANGE_M):
                continue
            angle = scan.angle_min + index * scan.angle_increment
            x = distance * math.cos(angle)
            y = distance * math.sin(angle)
            if any(math.hypot(x - cx, y - cy) <= POST_RADIUS_M for cx, cy in POST_CENTERS):
                scan.ranges[index] = math.nan
        self.output.publish(scan)


if __name__ == "__main__":
    rclpy.init()
    node = PostFilter()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
