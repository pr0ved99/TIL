"""Replay the December USB logs with the installed RosEkf. No live robot input."""
import argparse
from bisect import bisect_left
from collections import defaultdict
import csv
from io import BytesIO
import json
import os
import math
from pathlib import Path
import statistics
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from rclpy.serialization import deserialize_message, serialize_message
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
import rosbag2_py
import xacro
from tf2_msgs.msg import TFMessage

from drive_clock import cases, continuous, require, usb, video
from live_odom import increments
from wifi_replay import messages
from wifi_samples import Decision
from local_dds import udp_environment
from wheel_odom import PROJECT, URDF, WheelOdometry

HERE = Path(__file__).resolve().parent
CONFIG = HERE.parents[1] / "src/tmr_sim/config/ekf.yaml"
LOG = PROJECT / "assets/logs/sensor_design"
PHASES = range(10)
EPOCH_MS = 10000


def imu_height():
    """The physical model has two unrotated, fixed vertical joints."""
    doc = xacro.process_file(str(URDF), mappings={"physical_c1": "true"})
    joints = {j.getAttribute("name"): j for j in doc.getElementsByTagName("joint")}
    z = 0.
    for name, parent, child in (("base_footprint_joint", "base_footprint", "base_link"),
                                ("imu_joint", "base_link", "imu_link")):
        joint = joints[name]
        origin = joint.getElementsByTagName("origin")[0]
        x, y, height = map(float, origin.getAttribute("xyz").split())
        require(joint.getAttribute("type") == "fixed" and x == y == 0
                and joint.getElementsByTagName("parent")[0].getAttribute("link") == parent
                and joint.getElementsByTagName("child")[0].getAttribute("link") == child
                and not any(map(float, origin.getAttribute("rpy").split())), "check IMU mounting")
        z += height
    return z


def packets(enc, gyro, on):
    """Preserve USB delivery order and payloads. Shift each run by one constant."""
    for series in (enc, gyro):
        require(all(a[1] < b[1] for a, b in zip(series, series[1:])), "USB clock rollback")
    floor = min(pc-s.ms for s, pc in enc + gyro)
    model = WheelOdometry()
    events = []
    for (old, _), (s, pc) in zip(enc, enc[1:]):
        delta = increments(old, s)
        ns = (EPOCH_MS + s.ms-on)*10**6
        _, msg = next(messages(model, "wheel", Decision("publish", increment=delta), ns))
        events.append((pc-floor-on, "W", msg))
    for s, pc in gyro:
        ns = (EPOCH_MS + s.ms-on)*10**6
        _, msg = next(messages(model, "gyro", Decision("publish", sample=s), ns))
        events.append((pc-floor-on, "G", msg))
    events.sort(key=lambda e: e[0])
    require(all(b[0] > a[0] for a, b in zip(events, events[1:])), "ambiguous receipt order")
    return model, events


def stamp_ns(msg):
    return msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec


def encode(name, duration, height, events):
    buf = BytesIO()
    buf.write(f"{name} {duration} {height} {len(events)}\n".encode())
    for ms, kind, msg in events:
        cdr = serialize_message(msg)
        buf.write(f"{kind} {ms} {len(cdr)}\n".encode())
        buf.write(cdr)
    return buf.getvalue()


def inputs():
    height = imu_height()
    data, refs = [], {}
    for name, folder, path, trial in cases():
        r = trial["stm_result"]
        on, off = r["gd_on"], r["gd_off"]
        lo, hi = on - 800, off + 900
        require(0 < on < off and trial["base"] == r["gd_base"], "invalid output interval")
        with ZipFile(folder / "capture.zip") as z:
            enc, gyro = usb(z, "usb/" if path == "wifi/" else path, r, lo, hi)
        for series, mod in ((enc, 2**32), (gyro, 256)):
            continuous([s for s, _ in series], mod, lo, hi)
        require(all(increments(a[0], b[0])[:2] == (0, 0)
                    for a, b in ((enc[0], enc[1]), (enc[-2], enc[-1]))), "moving endpoints")
        model, events = packets(enc, gyro, on)
        require(name not in refs, "repeated session")
        data.append(encode(name, off-on, height, events))
        mm, deg, shift = video(folder, r["gd_base"])
        refs[name] = dict(run=name, base=r["gd_base"], duration_ms=off-on,
                          wheel_n=len(enc)-1, imu_n=len(gyro),
                          wheel_x_mm=model.x*1000, wheel_y_mm=model.y*1000,
                          wheel_deg=math.degrees(model.yaw),
                          video_mm=mm, video_deg=deg, video_shift_mm=shift)
    return b"".join(data), refs

def scan_timing():
    """Use a separate archived session to test interpolation coverage, not drive error."""
    bag = LOG / "2026-12-14_sensor_link_25/run01/bag"
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(bag), storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    topics = ("/c1_live/scan", "/c1_map/scan", "/odom", "/tf")
    reader.set_filter(rosbag2_py.StorageFilter(topics=list(topics)))
    series = {key: [] for key in topics}
    while reader.has_next():
        topic, buf, receipt = reader.read_next()
        if topic == "/tf":
            for tf in deserialize_message(buf, TFMessage).transforms:
                if (tf.header.frame_id, tf.child_frame_id) == ("odom", "base_footprint"):
                    series[topic].append((stamp_ns(tf), receipt))
        else:
            msg = deserialize_message(buf, Odometry if topic == "/odom" else LaserScan)
            series[topic].append((stamp_ns(msg), receipt))
    scans, mapped, odom, transforms = (series[t] for t in topics)
    for rows in series.values():
        require(rows and all(a[0] < b[0] for a, b in zip(rows, rows[1:])), "unordered ROS headers")
    stamps = [t for t, _ in odom]
    require(stamps == [t for t, _ in transforms], "TF and odom times")
    require([t for t, _ in scans] == [t for t, _ in mapped], "scan retimed")
    delta, widths, waits = [], [], []
    for t, received in scans:
        i = bisect_left(stamps, t)
        if not 0 < i < len(stamps):
            continue
        delta.append(min(t-stamps[i-1], stamps[i]-t)/1e6)
        widths.append((stamps[i]-stamps[i-1])/1e6)
        waits.append((odom[i][1]-received)/1e6)
    require(delta, "no bracketed scans")
    return dict(session=bag.relative_to(LOG).as_posix(), scans=len(scans), odom_tf_pairs=len(odom),
                bracketed=len(delta), median_nearest_ms=statistics.median(delta),
                max_nearest_ms=max(delta), max_bracket_ms=max(widths),
                next_odom_recorded_later=sum(w > 0 for w in waits),
                max_later_ms=max(0., max(waits)))


def execute(exe, data):
    # No executor spin. Isolate the node's middleware on the existing loopback profile.
    with TemporaryDirectory() as tmp:
        env = udp_environment(dict(os.environ, ROS_DOMAIN_ID="194", ROS_LOG_DIR=tmp))
        command = [str(exe.resolve()), "--ros-args", "-r", "__node:=ekf_filter_node",
                   "--params-file", str(CONFIG), "-p", "use_sim_time:=false",
                   "-p", "odom0:=/wheel/odom", "-p", "publish_tf:=false"]
        return subprocess.run(command, env=env, input=data, check=True,
                              timeout=90, stdout=subprocess.PIPE).stdout.decode()


def parse(text):
    result = defaultdict(list)
    for line in text.splitlines():
        name, pc, p, tick, stamp, x, y, yaw = line.split()
        tick, stamp = int(tick), int(stamp)
        row = tick, stamp, float(x), float(y), math.degrees(float(yaw))
        require(all(map(math.isfinite, row)) and stamp <= tick, "invalid output")
        trail = result[name, int(pc), int(p)]
        require(not trail or (trail[-1][0] < tick and trail[-1][1] <= stamp), "unordered EKF")
        trail.append(row)
    return result


def distance(a, b):
    return math.hypot(a[2]-b[2], a[3]-b[3])


def compact(row):
    return {k: round(v, 6) if type(v) is float else v for k, v in row.items()}


def summarize(refs, trajectories):
    require(set(trajectories) == {(name, pc, p) for name in refs
                                  for pc in (0, 1) for p in PHASES}, "missing EKF runs")
    runs, pairs = [], []
    for name, ref in refs.items():
        phases = []
        paths = []
        for p in PHASES:
            a, b = (trajectories[name, c, p] for c in (0, 1))
            require([r[0] for r in a] == [r[0] for r in b], "different prediction grids")
            require(a[0][0] < 0 and a[-1][0] > (ref["duration_ms"]+900)*1e6, "short replay")
            entry = dict(run=name, phase=p, ticks=len(a),
                         stm_x_mm=a[-1][2], stm_y_mm=a[-1][3], stm_yaw_deg=a[-1][4],
                         pc_x_mm=b[-1][2], pc_y_mm=b[-1][3], pc_yaw_deg=b[-1][4],
                         end_xy_mm=distance(a[-1], b[-1]),
                         end_yaw_deg=abs(a[-1][4]-b[-1][4]),
                         peak_xy_mm=max(distance(m, n) for m, n in zip(a, b)),
                         peak_yaw_deg=max(abs(m[4]-n[4]) for m, n in zip(a, b)),
                         header_gap_ms=max(abs(m[1]-n[1]) for m, n in zip(a, b))/1e6)
            phases.append(entry)
            pairs.append(compact(entry))
            if p == 0:
                paths = [[round(m[0]/1e6, 3), *(round(v, 5) for v in (*m[2:], *n[2:]))]
                         for m, n in zip(a, b)]
        summary = dict(ref)
        for label in ("stm", "pc"):
            values = [r[label+"_yaw_deg"] for r in phases]
            summary[label+"_yaw_span_deg"] = max(values)-min(values)
            summary[label+"_shift_mm"] = math.hypot(phases[0][label+"_x_mm"], phases[0][label+"_y_mm"])
            for suffix in ("_x_mm", "_y_mm", "_yaw_deg"):
                summary[label+suffix] = phases[0][label+suffix]
        for key in ("end_xy_mm", "end_yaw_deg", "peak_xy_mm", "peak_yaw_deg", "header_gap_ms"):
            summary["max_"+key] = max(r[key] for r in phases)
        runs.append(dict(summary=compact(summary), path=paths))
    return runs, pairs


def table(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path, help="built ekf_replay/replay program")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    data, refs = inputs()
    runs, pairs = summarize(refs, parse(execute(args.replay, data)))
    scans = compact(scan_timing())
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    table(out / "summary.csv", [r["summary"] for r in runs])
    table(out / "phases.csv", pairs)
    (out / "scan.json").write_text(json.dumps(scans, indent=2, allow_nan=False)+"\n")
    html = Path(__file__).with_suffix(".html.in").read_text()
    payload = json.dumps(runs, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    (out / "compare.html").write_text(html.replace("__RUNS__", payload))


if __name__ == "__main__":
    main()
