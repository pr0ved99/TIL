"""Publish complete C1 revolutions received from the ESP32 over USB or HTTP."""

import argparse
import base64
from contextlib import closing
import http.client
import math
import re
import time
from urllib.parse import urlsplit
import zlib

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
import serial
from visualization_msgs.msg import Marker

from replay_esp_frame import decode_ranges, make_scan


class FrameReader:
    def __init__(self):
        self.header = None
        self.data = bytearray()

    def feed(self, line):
        if line.startswith(b"C1B1 "):
            self.header = None
            fields = line.split()
            if (len(fields) != 5 or not fields[1].isdigit() or not fields[2].isdigit()
                    or not re.fullmatch(rb"[0-9a-fA-F]{8}", fields[3])
                    or len(fields[4]) != 1920):
                raise ValueError("Invalid C1B1 frame header or payload length")
            data = base64.b64decode(fields[4], validate=True)
            if zlib.crc32(data) != int(fields[3], 16):
                raise ValueError("C1B1 checksum mismatch")
            return int(fields[1]), decode_ranges(data, int(fields[2]))
        line = re.sub(rb"\x1b\[[0-9;]*m", b"", line)
        _, tag, payload = line.partition(b"c1_frame: ")
        if not tag:
            return None
        payload = payload.strip()
        if payload.startswith(b"BEGIN"):
            self.data.clear()
            self.header = re.fullmatch(rb"BEGIN scan=(\d+) bins=(\d+)", payload)
        elif self.header and payload == b"END":
            header, self.header = self.header, None
            return int(header[1]), decode_ranges(self.data, int(header[2]))
        elif self.header:
            if not re.fullmatch(rb"[0-9a-fA-F]{2}(?: [0-9a-fA-F]{2}){15}", payload):
                self.header = None
                raise ValueError("Malformed frame row")
            self.data.extend(bytes.fromhex(payload.decode("ascii")))
            if len(self.data) > 1440:
                self.header = None
                raise ValueError("Frame exceeds 720 bins")
        return None


def serial_lines(port):
    partial = bytearray()
    discard = False
    while rclpy.ok():
        chunk = port.read(max(1, min(port.in_waiting, 8192)))
        if not chunk:
            continue
        pieces = chunk.split(b"\n")
        for index, piece in enumerate(pieces):
            if not discard:
                partial.extend(piece)
                if len(partial) > 2048:
                    partial.clear()
                    discard = True
            if index < len(pieces) - 1:
                yield None if discard else bytes(partial)
                partial.clear()
                discard = False


def usb_lines(path):
    device = serial.Serial(baudrate=115200, timeout=0.10, exclusive=True)
    device.dtr = False
    device.rts = False
    device.port = path
    with device as port:
        yield from serial_lines(port)


def http_lines(url, logger):
    retry_interval = 0.5
    connection = http.client.HTTPConnection(url.hostname, url.port, timeout=retry_interval)
    target = url.path or "/"
    if url.query:
        target += f"?{url.query}"
    try:
        while rclpy.ok():
            started = time.monotonic()
            try:
                connection.request("GET", target)
                response = connection.getresponse()
                body = response.read(2049)
            except (OSError, http.client.HTTPException) as error:
                connection.close()
                logger.warning(f"Waiting for ESP32 Wi-Fi: {error}", throttle_duration_sec=5)
                # Count time spent waiting for the failed request toward the retry interval.
                time.sleep(max(0.0, retry_interval - (time.monotonic() - started)))
                continue
            if response.status == 200:
                if len(body) > 2048 or not body.startswith(b"C1B1 "):
                    raise OSError("Expected one C1B1 response of at most 2048 bytes")
                yield body
            elif response.status != 204:
                raise OSError(f"HTTP {response.status} {response.reason}")
            time.sleep(max(0.0, 0.04 - (time.monotonic() - started)))
    finally:
        connection.close()


def front_readout(scan, number):
    # The bridge produces a 360-degree scan with its middle bin facing forward.
    middle = len(scan.ranges) // 2
    half_width = round(math.radians(5) / scan.angle_increment)
    sector = scan.ranges[middle - half_width:middle + half_width + 1]
    nearest = min((r for r in sector if scan.range_min <= r <= scan.range_max),
                  default=None)
    distance = f"{nearest:.2f} m" if nearest is not None else "no return"
    label = Marker()
    label.header = scan.header
    label.ns = "front_range"
    label.type = Marker.TEXT_VIEW_FACING
    label.pose.orientation.w = 1.0
    label.pose.position.x = -0.32
    label.pose.position.z = 0.04
    label.scale.z = 0.085
    label.color.r, label.color.g, label.color.b, label.color.a = 1.0, 1.0, 1.0, 1.0
    label.lifetime.nanosec = 800_000_000
    label.text = f"Front +/-5 deg: {distance}   |   scan {number}"
    return label


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="ESP32 USB serial device or http://ESP_IP/c1/scan")
    parser.add_argument("--scan-step", type=int, choices=(1, 2), default=1,
                        help="Expected Wi-Fi scan number increment (1 at 10 Hz, 2 at 5 Hz)")
    args = parser.parse_args()
    url = None
    if "://" in args.source:
        try:
            url = urlsplit(args.source)
            if (url.scheme != "http" or not url.hostname or url.port == 0
                    or url.username is not None or url.fragment):
                parser.error("Use an ESP32 HTTP scan URL such as http://ESP_IP/c1/scan")
        except ValueError as error:
            parser.error(str(error))
    rclpy.init()
    node = rclpy.create_node("c1_live_bridge")
    publisher = node.create_publisher(LaserScan, "/c1_live/scan", qos_profile_sensor_data)
    readout = node.create_publisher(Marker, "/c1_live/front_range", 1)
    reader = FrameReader()
    previous = None
    try:
        with closing(http_lines(url, node.get_logger()) if url else usb_lines(args.source)) as lines:
            node.get_logger().info(f"Waiting for C1 frames on {args.source}")
            for line in lines:
                if line is None:
                    reader.header = None
                    node.get_logger().warning("Dropped oversized console line")
                    continue
                try:
                    frame = reader.feed(line)
                except ValueError as error:
                    node.get_logger().warning(f"Dropped C1 frame: {error}")
                    continue
                if frame is not None:
                    number, raw = frame
                    if url and previous is not None:
                        if number == previous:
                            continue
                        expected = previous + args.scan_step
                        if number != expected:
                            node.get_logger().warning(
                                f"C1 scan sequence expected {expected}, received {number}")
                    previous = number
                    scan = make_scan(raw, "c1_live_laser")
                    # Diagnostic view uses host reception time, not LiDAR acquisition time.
                    scan.header.stamp = node.get_clock().now().to_msg()
                    publisher.publish(scan)
                    readout.publish(front_readout(scan, number))
                    node.get_logger().info(f"Published C1 scan {number}")
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except (OSError, http.client.HTTPException) as error:
        raise SystemExit(f"Cannot read {args.source}: {error}") from error
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
