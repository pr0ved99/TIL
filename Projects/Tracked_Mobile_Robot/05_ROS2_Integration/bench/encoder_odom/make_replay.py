"""Make a ROS 2 odometry bag from one accepted observer-v5 encoder drive."""
import argparse
import json
import math
from pathlib import Path
import tempfile

import rosbag2_py
from builtin_interfaces.msg import Time
from rclpy.serialization import serialize_message
from tf2_msgs.msg import TFMessage

from wheel_odom import WheelOdometry
from analyze_encoder_distance import analyze


def accepted_samples(report, scale):
    windows = [w for w in analyze(report, scale)["windows"] if w["status"] == "ACCEPTED"]
    if len(windows) != 1:
        raise ValueError(f"Expected one accepted drive, found {len(windows)}")
    window = windows[0]
    # The analyzer validates continuity and rejects conflicting duplicate TELs.
    unique = {}
    for row in report["telemetry"]:
        if (row["boot_id"] == window["boot_id"]
                and window["start"]["ms"] <= row["ms"] <= window["end"]["ms"]):
            unique.setdefault(row["tel_count"], row)
    if len(unique) != window["source_samples"]:
        raise ValueError("Telemetry sample count disagrees with accepted drive")
    return list(unique.values())


def write_drive(output, rows, model):
    writer = rosbag2_py.SequentialWriter()
    writer.open(rosbag2_py.StorageOptions(uri=str(output), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    for name, msg_type in [("/odom", "nav_msgs/msg/Odometry"), ("/tf", "tf2_msgs/msg/TFMessage"),
                           ("/joint_states", "sensor_msgs/msg/JointState")]:
        writer.create_topic(rosbag2_py.TopicMetadata(id=0, name=name, type=msg_type,
                                                    serialization_format="cdr"))

    left = int(rows[0]["left_count"])
    right = int(rows[0]["right_count"])
    previous_ms = None
    published = 0
    for row in rows:
        ms = row["encoder_t_ms"]
        if ms == previous_ms:
            continue
        delta_s = (ms - previous_ms) / 1000 if previous_ms is not None else 0.0
        if delta_s < 0:
            raise ValueError("Encoder clock went backwards")
        new_left, new_right = int(row["left_count"]), int(row["right_count"])
        sec, sub_ms = divmod(ms, 1000)
        stamp = Time(sec=sec, nanosec=sub_ms * 1_000_000)
        odom, tf, joints = model.update(new_left - left, new_right - right, delta_s, stamp)
        previous_ms, left, right = ms, new_left, new_right
        for topic, msg in [("/odom", odom), ("/tf", TFMessage(transforms=[tf])),
                           ("/joint_states", joints)]:
            writer.write(topic, serialize_message(msg), ms * 1_000_000)
        published += 1
    writer.close()
    print(f"{published} samples, track spacing {model.spacing:.3f} m, signed centre distance "
          f"{model.centre_distance:.6f} m, x {model.x:.6f} m, y {model.y:.6f} m, yaw {math.degrees(model.yaw):.3f} deg")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="observer-v5 browser_report.json")
    parser.add_argument("output", type=Path, help="new bag directory")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output directory already exists")
    model = WheelOdometry()
    rows = accepted_samples(json.loads(args.input.read_text(encoding="utf-8-sig")), model.mm_per_count)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
        bag = Path(temp) / args.output.name
        write_drive(bag, rows, model)
        bag.rename(args.output)


if __name__ == "__main__":
    main()
