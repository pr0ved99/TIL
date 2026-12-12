"""Read STM32 USB bench telemetry and publish wheel odometry and gyroscope data."""
import argparse
import re
import time
from typing import NamedTuple

import rclpy
from rclpy.executors import ExternalShutdownException
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu, JointState
import serial
from tf2_ros import TransformBroadcaster

from wheel_odom import WheelOdometry

ENC = re.compile(rb"ENC,seq=(\d{1,10}),t_ms=(\d{1,10}),tim3=(\d{1,5}),tim5=(\d{1,10})\r?\n")
GYRO = re.compile(rb"IMU_GYRO,rx_ms=(\d{1,10}),seq=(\d{1,3}),"
                  rb"x_mrad_s=(-?\d{1,10}),y_mrad_s=(-?\d{1,10}),z_mrad_s=(-?\d{1,10})\r?\n")
U32 = 1 << 32
MAX_GAP_MS = 300  # The ADC bench stops after 300 ms without a block.
# Provisional standard deviations for the EKF bench, in m/s and rad/s respectively.
BENCH_VX_STD = 0.05
BENCH_GYRO_STD = 0.02


class Sample(NamedTuple):
    seq: int
    ms: int
    tim3: int
    tim5: int


def decode(line):
    match = ENC.fullmatch(line)
    if not match:
        raise ValueError("Malformed encoder record")
    sample = Sample(*(int(field) for field in match.groups()))
    if sample.tim3 >= 65536 or max(sample.seq, sample.ms, sample.tim5) >= U32:
        raise ValueError("Encoder field exceeds hardware width")
    return sample


def counter_delta(current, previous, modulus):
    half = modulus // 2
    delta = (current - previous + half) % modulus - half
    if delta == -half:
        raise ValueError("Ambiguous half-turn of the hardware counter")
    return delta


def increments(old, new):
    dt_ms = (new.ms - old.ms) % U32
    if (new.seq - old.seq) % U32 != 1 or not 0 < dt_ms <= MAX_GAP_MS:
        raise ValueError("Sequence or STM32 clock discontinuity")
    left = -counter_delta(new.tim3, old.tim3, 1 << 16)
    right = counter_delta(new.tim5, old.tim5, U32)
    return left, right, dt_ms / 1000


def decode_gyro(line):
    match = GYRO.fullmatch(line)
    if not match:
        raise ValueError("Malformed gyro record")
    ms, seq, *rates = (int(field) for field in match.groups())
    if ms >= U32 or seq > 255 or any(not -(1 << 31) <= rate < (1 << 31) for rate in rates):
        raise ValueError("Gyro field exceeds firmware width")
    return (ms, seq), rates


def gyro_message(rates, stamp):
    msg = Imu()
    msg.header.stamp = stamp
    msg.header.frame_id = "imu_link"
    msg.angular_velocity.x, msg.angular_velocity.y, msg.angular_velocity.z = (
        rate / 1000.0 for rate in rates
    )
    # This report only measures angular velocity. Its covariance is unknown (all zeros).
    msg.orientation_covariance[0] = -1.0
    msg.linear_acceleration_covariance[0] = -1.0
    return msg


def receive(port, node, publish, publish_gyro):
    # One connection is one epoch. Never integrate across a USB disconnect.
    previous = None
    previous_gyro_id = None
    partial = bytearray()
    discard = False
    last_sample = time.monotonic()
    active = False
    while rclpy.ok():
        chunk = port.read(min(max(port.in_waiting, 1), 2048))
        now = time.monotonic()
        if now - last_sample > MAX_GAP_MS / 1000:
            previous = None
            if active:
                node.get_logger().warning("Encoder stream paused")
                active = False
        for piece in chunk.splitlines(keepends=True):
            if not discard:
                partial.extend(piece)
                if len(partial) > 256:
                    discard = True
            if not piece.endswith(b"\n"):
                continue
            line = bytes(partial)
            partial.clear()
            dropped, discard = discard, False
            if line.rstrip(b"\r\n") == b"IMU_GYRO,TX_OK":
                previous_gyro_id = None
            if line.startswith(b"IMU_GYRO,rx_ms="):
                try:
                    if dropped:
                        raise ValueError("Oversized gyro record")
                    sample_id, rates = decode_gyro(line)
                except ValueError as exc:
                    node.get_logger().warning(str(exc), throttle_duration_sec=2.0)
                    continue
                if sample_id != previous_gyro_id:
                    publish_gyro(gyro_message(rates, node.get_clock().now().to_msg()))
                    previous_gyro_id = sample_id
                continue
            if not line.startswith(b"ENC,"):
                continue
            try:
                if dropped:
                    raise ValueError("Oversized encoder record")
                current = decode(line)
            except ValueError as exc:
                previous = None
                node.get_logger().warning(str(exc), throttle_duration_sec=2.0)
                continue
            if previous == current:
                continue
            if previous is not None and previous.seq == current.seq:
                previous = None
                node.get_logger().warning("Conflicting encoder samples for one sequence",
                                          throttle_duration_sec=2.0)
                continue
            old, previous = previous, current
            last_sample = now
            if old is None:
                continue
            try:
                delta = increments(old, current)
            except ValueError as exc:
                node.get_logger().warning(str(exc), throttle_duration_sec=2.0)
                continue
            publish(delta)
            if not active:
                node.get_logger().info(f"Receiving encoder samples at STM32 ms={current.ms}")
                active = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="ST-LINK virtual serial port")
    parser.add_argument("--mode", choices=("encoder", "ekf"), default="encoder")
    args = parser.parse_args()
    model = WheelOdometry()
    rclpy.init()
    node = rclpy.create_node("live_encoder_odom")
    ekf = args.mode == "ekf"
    odometry = node.create_publisher(Odometry, "/wheel/odom" if ekf else "/odom", 10)
    imu = node.create_publisher(Imu, "/imu/data", 10)
    joint_states = node.create_publisher(JointState, "/joint_states", 10)
    transforms = None if ekf else TransformBroadcaster(node)

    def publish(delta):
        odom, transform, joints = model.update(*delta, node.get_clock().now().to_msg())
        if ekf:
            odom.twist.covariance[0] = BENCH_VX_STD ** 2
        odometry.publish(odom)
        joint_states.publish(joints)
        if transforms is not None:
            transforms.sendTransform(transform)

    def publish_gyro(msg):
        if ekf:
            for diagonal in (0, 4, 8):
                msg.angular_velocity_covariance[diagonal] = BENCH_GYRO_STD ** 2
        imu.publish(msg)

    try:
        while rclpy.ok():
            try:
                device = serial.Serial(baudrate=115200, timeout=0.05, exclusive=True)
                device.dtr = device.rts = False
                device.port = args.port
                with device:
                    device.reset_input_buffer()
                    node.get_logger().info("Listening for STM32 USB encoder and gyro data")
                    receive(device, node, publish, publish_gyro)
            except (OSError, serial.SerialException) as exc:
                node.get_logger().warning(f"Waiting for ST-LINK: {exc}", throttle_duration_sec=5.0)
                time.sleep(1)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
