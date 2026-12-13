"""View the recorded SENSOR-LINK-16 trial locally. No robot, IP or serial port required."""
from contextlib import ExitStack
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile

import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
import rosbag2_py
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
from visualization_msgs.msg import Marker
import xacro

from check_scan import bench, deserialize_message, front_readout, time_ns

HERE = Path(__file__).resolve().parent
RUN = HERE / "run01"


def scan_numbers():
    # Use the saved acquisition order even if RViz subscribes after playback starts.
    numbers = [int(s) for s in re.findall(r"Published C1 scan (\d+)", (RUN / "scan.log").read_text())]
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(RUN / "bag"), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    stamps = []
    while reader.has_next():
        topic, raw, _ = reader.read_next()
        if topic == "/c1_live/scan":
            stamps.append(time_ns(deserialize_message(raw, LaserScan)))
    assert len(stamps) == len(numbers) == len(set(stamps))
    return dict(zip(stamps, numbers))


def stop(job):
    if job.poll() is None:
        job.send_signal(signal.SIGINT)
        try:
            job.wait(timeout=5)
        except subprocess.TimeoutExpired:
            job.terminate()
            job.wait(timeout=3)


def replay():
    lookup = scan_numbers()
    model = xacro.process_file(str(bench.parent / "src/tmr_description/urdf/tmr.urdf.xacro"),
                               mappings={"physical_c1": "true"}).toxml()
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        cfg = Path(tmp) / "REPLAY_SENSOR_LINK_16.rviz"
        original = (bench / "rplidar_c1/C1_wifi_ekf.rviz").read_text()
        cfg.write_text(original.replace("Live C1 scan", "REPLAY 16 - C1"))
        rclpy.init(args=[])
        stack.callback(rclpy.try_shutdown)
        node = rclpy.create_node("tmr_recorded_readout")
        stack.callback(node.destroy_node)
        desc = node.create_publisher(String, "/robot_description",
                                     QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        desc.publish(String(data=model))
        pub = node.create_publisher(Marker, "/c1_live/front_range", 1)

        def readout(scan):
            pub.publish(front_readout(scan, lookup[time_ns(scan)]))

        node.create_subscription(LaserScan, "/c1_live/scan", readout, qos_profile_sensor_data)
        rviz = subprocess.Popen(["rviz2", "-d", str(cfg), "--ros-args", "-p", "use_sim_time:=true"])
        stack.callback(stop, rviz)
        bag = subprocess.Popen(["ros2", "bag", "play", str(RUN / "bag"), "--disable-keyboard-controls",
                                "--clock", "60", "--delay", "3", "--topics",
                                "/tf_static", "/tf", "/odom", "/c1_live/scan"])
        stack.callback(stop, bag)
        while rclpy.ok() and bag.poll() is None and rviz.poll() is None:
            rclpy.spin_once(node, timeout_sec=0.1)
        if bag.returncode:
            raise RuntimeError("Playback failed")


if __name__ == "__main__":
    if os.getenv("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST" or not int(os.getenv("ROS_DOMAIN_ID", 0)):
        raise SystemExit("Choose an unused, nonzero localhost-only ROS domain for replay.")
    replay()
