"""Publish one saved ESP32 C1 hex dump as a stationary ROS LaserScan."""

import argparse
import math
from pathlib import Path
import re
import struct

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


def read_frame(path):
    payloads = [line.split("c1_frame: ", 1)[1].strip()
                for line in path.read_text().splitlines() if "c1_frame: " in line]
    if not payloads or payloads[-1] != "END":
        raise ValueError("Missing complete c1_frame dump")
    header = re.fullmatch(r"BEGIN scan=(\d+) bins=(\d+)", payloads[0])
    if not header:
        raise ValueError("Missing c1_frame BEGIN header")
    data = bytes.fromhex(" ".join(payloads[1:-1]))
    return int(header[1]), decode_ranges(data, int(header[2]))


def decode_ranges(data, filled_bins):
    if len(data) != 1440:
        raise ValueError(f"Expected 1440 bytes for 720 bins, found {len(data)}")
    raw = struct.unpack("<720H", data)
    if sum(value != 0 for value in raw) != filled_bins:
        raise ValueError("Number of filled bins differs from BEGIN header")
    return raw


def make_scan(raw, frame_id="c1_replay_laser"):
    scan = LaserScan()
    scan.header.frame_id = frame_id
    count = len(raw)
    scan.angle_min = -math.pi
    scan.angle_increment = math.tau / count
    scan.angle_max = scan.angle_min + (count - 1) * scan.angle_increment
    # Match the recorded C1 USB driver's range limits. This dump has no sample times.
    scan.range_min = 0.05
    scan.range_max = 15.0
    # Native bin 0 faces forward and bin numbers increase clockwise.
    ranges = []
    for ros_index in range(count):
        native_index = (count // 2 - ros_index) % count
        value = raw[native_index]
        ranges.append(value / 4000.0 if value else math.nan)
    scan.ranges = ranges
    return scan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    try:
        number, raw = read_frame(args.capture)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    scan = make_scan(raw)
    rclpy.init()
    node = rclpy.create_node("c1_frame_replay")
    publisher = node.create_publisher(LaserScan, "/c1_replay/scan", qos_profile_sensor_data)

    def publish():
        scan.header.stamp = node.get_clock().now().to_msg()
        publisher.publish(scan)

    node.create_timer(0.5, publish)
    node.get_logger().info(f"Replaying saved C1 revolution {number} on /c1_replay/scan")
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
