"""Collect one stationary Wi-Fi/EKF bench. External private IP file, no drive interface."""
import argparse
from contextlib import ExitStack
import gzip
import ipaddress
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import tempfile
import time

from ament_index_python.packages import get_package_prefix
import xacro

HERE = Path(__file__).resolve().parent
ROS = HERE.parents[3] / "05_ROS2_Integration"
OBSERVER = HERE.parent / "2026-12-13_sensor_link_02/observe.mjs"


def stop(job):
    if job.poll() is None:
        job.send_signal(signal.SIGINT)
        try:
            job.wait(timeout=5)
        except subprocess.TimeoutExpired:
            job.kill()
            job.wait()


def executable(pkg, name):
    return str(Path(get_package_prefix(pkg)) / "lib" / pkg / name)


def run(args, tmp, stack):
    out = args.output
    out.mkdir()
    log = stack.enter_context((out / "nodes.log").open("w"))

    def spawn(cmd, stdout=log, **opts):
        proc = subprocess.Popen(cmd, stdout=stdout, stderr=log, **opts)
        stack.callback(stop, proc)
        return proc

    model = xacro.process_file(str(ROS / "src/tmr_description/urdf/tmr.urdf.xacro"),
                               mappings={"physical_c1": "true"}).toxml()
    params = tmp / "model.yaml"
    params.write_text(json.dumps({"robot_state_publisher": {"ros__parameters": {
        "robot_description": model, "use_sim_time": False}}}))
    rsp = spawn([executable("robot_state_publisher", "robot_state_publisher"),
                 "--ros-args", "--params-file", str(params)])
    options = ["-p", "predict_to_current_time:=true", "-p", "smooth_lagged_data:=true",
               "-p", "history_length:=0.5"] if args.history else []
    (out / "settings.json").write_text(json.dumps({"history": args.history, "ekf_args": options,
                                                   "c1": args.c1},
                                                  indent=2) + "\n")
    ekf = spawn([executable("robot_localization", "ekf_node"), "--ros-args",
                 "-r", "__node:=ekf_filter_node", "--params-file",
                 str(ROS / "src/tmr_sim/config/ekf.yaml"), "-p", "use_sim_time:=false",
                 "-p", "odom0:=/wheel/odom", "-p", "publish_tf:=true",
                 "-r", "odometry/filtered:=/odom", *options])
    recorder = spawn(["ros2", "bag", "record", "--disable-keyboard-controls", "-s", "mcap",
                      "-o", str(out / "bag"), "--topics", "/wheel/odom", "/imu/data",
                      "/joint_states", "/odom", "/tf", "/tf_static", "/c1_live/scan"])
    report = stack.enter_context((out / "bridge.json").open("w"))
    bridge = spawn([sys.executable, str(ROS / "bench/encoder_odom/wifi_stationary.py")],
                   stdin=subprocess.PIPE, stdout=report)
    deadline = time.monotonic() + 14
    while True:
        if time.monotonic() > deadline or any(p.poll() is not None for p in (bridge, ekf, rsp, recorder)):
            raise RuntimeError("Stationary ROS bring-up failed")
        text = (out / "nodes.log").read_text()
        if "READY" in text and all(t in text for t in ["/wheel/odom", "/imu/data", "/joint_states", "/odom"]):
            break
        time.sleep(.2)
    time.sleep(1)
    print("Connected. Receiving stationary status for 35 s.", flush=True)
    observer = spawn([args.node, str(OBSERVER), str(args.host_file)], stdout=subprocess.PIPE,
                     bufsize=0)
    scan = None
    with gzip.open(out / "status.ndjson.gz", "wb") as raw, selectors.DefaultSelector() as poll:
        poll.register(observer.stdout, selectors.EVENT_READ)
        deadline = time.monotonic() + 43
        while poll.select(timeout=6):
            if time.monotonic() > deadline:
                raise TimeoutError("Observer exceeded time limit")
            block = observer.stdout.read(16384)
            if not block:
                break
            raw.write(block)
            bridge.stdin.write(block)
            bridge.stdin.flush()
            # Start the optional C1 request only after the stationary checks are running.
            if args.c1 and scan is None and time.monotonic() > deadline - 41:
                if bridge.poll() is not None or observer.poll() is not None:
                    raise RuntimeError("Cannot start C1 without stationary receiver")
                ip = ipaddress.IPv4Address(args.host_file.read_text().strip())
                if not ip.is_private or ip.is_loopback:
                    raise ValueError("Expected the ESP32 LAN address")
                scan_log = stack.enter_context((tmp / "scan.log").open("w"))
                scan = subprocess.Popen([sys.executable, str(ROS / "bench/rplidar_c1/live_esp_frame.py"),
                                         f"http://{ip}:8080/c1/scan", "--scan-step", "1"],
                                        stdout=scan_log, stderr=scan_log)
                def finish_scan():
                    stop(scan)
                    text = (tmp / "scan.log").read_text().replace(str(ip), "ESP")
                    (out / "scan.log").write_text(text)
                stack.callback(finish_scan)
            if scan is not None and scan.poll() is not None:
                raise RuntimeError("C1 bridge stopped")
        else:
            raise TimeoutError("No WebSocket data")
    if scan is not None:
        stop(scan)
    bridge.stdin.close()
    if observer.wait(timeout=3) != 0 or bridge.wait(timeout=4) != 0:
        raise RuntimeError("Stationary observer or ROS conversion stopped early")
    if any(p.poll() is not None for p in (ekf, rsp, recorder)):
        raise RuntimeError("ROS process stopped early")
    print((out / "bridge.json").read_text())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host_file", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--node", default="node")
    parser.add_argument("--history", action="store_true", help="Predict now, retain 0.5 s of history")
    parser.add_argument("--c1", action="store_true",
                        help="Request C1 scans only after the physical power check")
    args = parser.parse_args()
    if os.getenv("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST" or not int(os.getenv("ROS_DOMAIN_ID", 0)):
        raise SystemExit("Use an isolated local ROS domain")
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        run(args, Path(tmp), stack)
