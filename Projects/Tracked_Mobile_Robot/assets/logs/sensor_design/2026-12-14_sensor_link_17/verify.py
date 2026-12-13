"""Check loopback transport, all ROS inputs and the EKF transform without running the robot."""
from collections import defaultdict
import gzip
import json
import math
from pathlib import Path
import sys

import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "05_ROS2_Integration/bench/encoder_odom"))
from wifi_motion import Motion, pc_time_ns
from loopback import SOURCE


def stamp(msg):
    return msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec


def check(folder):
    server = json.loads((folder / "server.json").read_text())
    assert server["client_data_frames"] == 0 and server["closed"]
    with gzip.open(SOURCE, "rt") as src, gzip.open(folder / "status.ndjson.gz", "rt") as rx:
        original = [v["status"] for v in map(json.loads, src) if "status" in v]
        rows = list(map(json.loads, rx))
    assert len(rows) == server["sent"] and len(rows) > 2
    assert [r["status"] for r in rows] == original[:len(rows)]

    run = Motion()
    expected, actual = defaultdict(list), defaultdict(list)
    last_change = {}
    movement_after_disarm = 0
    for row in rows:
        s = row["status"]
        before = (run.model.left_count, run.model.right_count)
        for topic, msg in run.process(row, pc_time_ns(row)):
            expected[topic].append(msg)
            last_change[topic] = pc_time_ns(row)
        if s["state"] == "DISARMED" and before != (run.model.left_count, run.model.right_count):
            movement_after_disarm += 1
    delta = [int(rows[-1]["status"][name]) - int(original[0][name])
             for name in ("left_count", "right_count")]
    assert delta == run.report()["delta_counts"]
    assert len(expected["/wheel/odom"]) == len({r["status"]["tel_count"] for r in rows}) - 1
    assert len(expected["/imu/data"]) == len({r["status"]["gyro"]["rx_ms"] for r in rows}) - 1

    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(folder / "bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    types = {t.name: get_message(t.type) for t in reader.get_all_topics_and_types()}
    static = {}
    arrived = {}
    while reader.has_next():
        topic, payload, ns = reader.read_next()
        arrived[topic] = ns
        msg = deserialize_message(payload, types[topic])
        if topic == "/tf":
            actual[topic].extend(t for t in msg.transforms if
                                 (t.header.frame_id, t.child_frame_id) == ("odom", "base_footprint"))
        elif topic == "/tf_static":
            static.update({t.child_frame_id: t.header.frame_id for t in msg.transforms})
        else:
            actual[topic].append(msg)

    assert static["imu_link"] == "base_link" and static["base_link"] == "base_footprint"
    for topic, wanted in expected.items():
        assert actual[topic] == wanted, (topic, len(actual[topic]), len(wanted))
    odom = actual["/odom"]
    assert len(odom) == len(actual["/tf"]) > 1
    for m, tf in zip(odom, actual["/tf"]):
        assert m.header == tf.header and m.child_frame_id == tf.child_frame_id
        assert m.pose.pose.orientation == tf.transform.rotation
        p, q = m.pose.pose.position, tf.transform.translation
        assert (p.x, p.y, p.z) == (q.x, q.y, q.z)
    for group in actual.values():
        assert all(stamp(a) < stamp(b) for a, b in zip(group, group[1:]))
    speeds = [m.twist.twist.linear.x for m in odom]
    radial = [math.hypot(m.pose.pose.position.x, m.pose.pose.position.y) for m in odom]
    assert max(radial) > 0 and max(speeds) > 0
    if len(rows) == len(original):
        assert min(speeds) < 0 and movement_after_disarm > 0
    launch = (folder / "launch.log").read_text()
    assert "not updated within 250 ms" in launch
    assert "ekf_node-2]: process has finished cleanly" in launch
    assert "robot_state_publisher-1]: process has finished cleanly" in launch
    last_sensor = min(last_change["/wheel/odom"], last_change["/imu/data"])
    gated = {}
    if "/tmr_motion/estimate" in actual:
        raw = actual["/tmr_motion/estimate"]
        # An EKF may predict further while launch is shutting down. Only forward
        # fresh, unchanged poses, and never restart after the cutoff.
        index = {stamp(msg): msg for msg in raw}
        assert all(index[stamp(msg)] == msg for msg in odom)
        assert stamp(odom[-1]) - last_sensor <= 250_000_000
        gated = dict(unchanged_poses=True, raw_ekf_total=len(raw),
                     raw_ekf_after_last_odom=sum(stamp(m)>stamp(odom[-1]) for m in raw),
                     last_sensor_rx_to_last_raw_ekf_ms=round((stamp(raw[-1])-last_sensor)/1e6, 3),
                     last_sensor_rx_to_last_odom_record_ms=round((arrived["/odom"]-last_sensor)/1e6, 3))
    return dict(**gated, source_rows=len(original), received_rows=len(rows), transport_match=True,
                inputs_match=True, odom_tf_match=True, sensor_report=run.report(),
                inputs={topic:len(values) for topic,values in expected.items()},
                wheel_updates_during_disarm=movement_after_disarm,
                odom_tf_pairs=len(odom),
                odom_hz=round((len(odom)-1)*1e9/(stamp(odom[-1])-stamp(odom[0])), 3),
                ekf_rate_errors=launch.count("Failed to meet update rate"),
                ekf_vx_range_mps=[round(f(speeds), 5) for f in (min,max)],
                estimated_peak_xy_m=round(max(radial), 5),
                last_sensor_rx_to_ws_close_ms=round((server["closed_ns"]-last_sensor)/1e6, 3),
                last_sensor_rx_to_last_odom_ms=round((stamp(odom[-1])-last_sensor)/1e6, 3),
                closed_after_silence=True, ekf_exited=True)


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
