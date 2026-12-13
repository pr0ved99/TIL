"""SENSOR-LINK-04. Audit original arrival order, replay accepted STM32 times."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from builtin_interfaces.msg import Time
from rclpy.serialization import serialize_message
import rosbag2_py

from live_odom import BENCH_GYRO_STD, BENCH_VX_STD, gyro_message
from wheel_odom import WheelOdometry
from wifi_samples import Receiver, HOLD_MS

TOPICS = {"/wheel/odom": "nav_msgs/msg/Odometry", "/joint_states": "sensor_msgs/msg/JointState",
          "/imu/data": "sensor_msgs/msg/Imu"}


def messages(model, stream, decision, ns):
    """Only accepted increments reach odometry. The EKF owns odom -> base_footprint."""
    sec, nano = divmod(ns, 1_000_000_000)
    stamp = Time(sec=sec, nanosec=nano)
    if stream == "wheel":
        odom, _, joints = model.update(*decision.increment, stamp)
        odom.twist.covariance[0] = BENCH_VX_STD ** 2
        yield "/wheel/odom", odom
        yield "/joint_states", joints
    else:
        imu = gyro_message(decision.sample.values, stamp)
        for i in (0, 4, 8):
            imu.angular_velocity_covariance[i] = BENCH_GYRO_STD ** 2
        yield "/imu/data", imu


def select(source, audit):
    receiver = Receiver()
    accepted = []
    stats = {"wheel": Counter(), "gyro": Counter()}
    audit.writerow(["row", "pc_ms", "esp_ms", "excess_ms", "wheel_ms", "tel", "wheel",
                    "gyro_ms", "seq", "gyro"])
    with gzip.open(source, "rt") as src:
        for i, raw in enumerate(src, 1):
            row = json.loads(raw)
            status = row["status"]
            decisions = receiver.feed(row["elapsed_ms"], status)
            if receiver.epoch != 1:
                raise ValueError(f"Split capture at reboot before replay (row {i})")
            fields = [i, row["elapsed_ms"], status["uptime_ms"], round(receiver.lag, 3)]
            for key, decision in zip(stats, decisions):
                stats[key][decision.reason] += 1
                sample = decision.sample
                fields.extend([sample.ms if sample else "", sample.seq if sample else "",
                               decision.reason])
                if decision.reason == "publish":
                    accepted.append((sample.ms, key, decision))
            audit.writerow(fields)
    if not all(c["publish"] for c in stats.values()):
        raise ValueError("Need both wheel and gyro measurements")
    return stats, sorted(accepted, key=lambda pair: pair[0])


def build(source, destination):
    if destination.exists():
        raise FileExistsError(destination)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        output = Path(tmp) / "replay"
        output.mkdir()
        with (output / "audit.csv").open("w", newline="") as f:
            stats, accepted = select(source, csv.writer(f, lineterminator="\n"))
        model = WheelOdometry()
        writer = rosbag2_py.SequentialWriter()
        storage = rosbag2_py.StorageOptions(uri=str(output / "input"), storage_id="mcap")
        writer.open(storage, rosbag2_py.ConverterOptions("", ""))
        try:
            for i, (topic, msg_type) in enumerate(TOPICS.items(), 1):
                writer.create_topic(rosbag2_py.TopicMetadata(
                    id=i, name=topic, type=msg_type, serialization_format="cdr"))
            for ms, key, decision in accepted:
                ns = ms * 1_000_000
                for topic, msg in messages(model, key, decision, ns):
                    writer.write(topic, serialize_message(msg), ns)
        finally:
            writer.close()
        # This Jazzy writer double-counts messages in the per-file YAML entry.
        # Ask rosbag2 to index the finalized MCAP itself.
        rosbag2_py.Reindexer().reindex(storage)
        report = {"time_base": "STM32 ms, simulated ROS time", "hold_ms": HOLD_MS, **stats}
        (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
        output.rename(destination)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="status.ndjson.gz")
    parser.add_argument("output", type=Path, help="a new directory")
    args = parser.parse_args()
    print(build(args.source, args.output))
