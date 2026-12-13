"""Record motion telemetry and C1 independently of a one-shot ROS pose reader."""
import argparse
from contextlib import ExitStack
import gzip
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.parse import urlsplit
import zlib

from analyze import HERE, bag, stamp, when
from check_recording import BENCH, wait, loopback
from local_dds import check_local, UDP
from map_replay import background
from wifi_motion import address, Motion, pc_time_ns


def check_start(raw, boot, expected_state):
    """Do not request a live scan unless telemetry confirms the expected stationary boot."""
    lines = zlib.decompressobj(31).decompress(raw.read_bytes()).split(b"\n")[:-1]
    rows = list(map(json.loads, lines))
    if len(rows) < 15 or not 0 <= time.monotonic_ns() - rows[-1]["monotonic_ns"] < 250_000_000:
        raise RuntimeError("No fresh status stream")
    run = Motion()
    for row in rows:
        s = row["status"]
        if (s["boot_id"] != boot or (s["state"], s["reason"]) not in expected_state
                or any(s[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps",
                                      "vx_mmps", "w_mradps", "err", "drop"))):
            raise RuntimeError("Unexpected controller state")
        run.process(row, pc_time_ns(row))
    if any(not v["publish"] for v in run.stats.values()) or any(run.report()["delta_counts"]):
        raise RuntimeError("Stationary sensor check failed")


def supervise(out, processes, deadline, simulator=None):
    """Latch each failure. Keep surviving sources until an explicit stop or the run deadline."""
    failures = {}
    while True:
        for name, proc in processes.items():
            if name not in failures and proc.poll() is not None:
                failures[name] = dict(time_ns=time.time_ns(), code=proc.returncode)
                print("STOP TEST. Process exited:", name, "Other recorders remain active.", flush=True)
                (out / "failure.json").write_text(json.dumps(failures, indent=2) + "\n")
        if (out / "STOP").exists() or time.monotonic() >= deadline:
            break
        if simulator is not None and simulator.poll() is not None:
            raise RuntimeError("Loopback simulator disconnected early")
        time.sleep(.05)
    return failures


def stop_pose(pose):
    # ros2 launch forwards SIGINT to its own children. Keep the file open until
    # they stop so that normal cleanup cannot look like a broken sensor stream.
    if pose.poll() is None:
        pose.send_signal(signal.SIGINT)
        try:
            pose.wait(8)
        except subprocess.TimeoutExpired:
            # Let the existing context manager terminate the process group.
            pass


def run(out, args):
    raw = out / "status.ndjson.gz"
    mapping = getattr(args, "mapping_nodes", {})
    observers = {}
    extra = ["/c1_map/scan", "/pose", "/map"] if mapping else []
    topics = "/wheel/odom /imu/data /joint_states /tf /tf_static /odom /tmr_motion/estimate".split()
    with ExitStack() as stack:
        def start(cmd, name):
            return stack.enter_context(background(cmd, out / (name + ".log")))

        server = None
        if args.replay:
            host = out / "host"
            server = start([sys.executable, __file__, str(out), "--simulate"], "mock")
            wait(host.exists, server)
            if urlsplit(address(host)).hostname != "127.0.0.1":
                raise RuntimeError("Replay requires localhost")
        else:
            host = args.host_file
            ip = urlsplit(address(host)).hostname
            if ip == "127.0.0.1" or list(Path("/dev").glob("ttyACM*")):
                raise RuntimeError("Check the battery-only setup and configured private address")
        rec = start(["ros2", "bag", "record", "-s", "mcap", "--disable-keyboard-controls",
                     "-o", str(out / "bag"), "--topics", *topics, "/c1_live/scan",
                     "/c1_live/front_range", *extra], "record")
        wait(lambda: "Recording..." in (out / "record.log").read_text(), rec)
        pose = start(["ros2", "launch", str(BENCH / "wifi_motion.launch.py"), "follow_log:=true",
                      "rviz:=" + ("false" if args.replay or mapping else "true"), "status_log:=" + str(raw)], "launch")
        wait(lambda: "Waiting for new raw capture" in (out / "launch.log").read_text(), pose)
        def subscribed():
            msg = (out / "record.log").read_text()
            return all(f"Subscribed to topic '{topic}'" in msg for topic in topics)
        wait(subscribed, rec)
        browser_log = getattr(args,"browser_log",None)
        direct = out/"direct.ndjson.gz" if browser_log else raw
        if browser_log:
            if args.replay or not Path(browser_log).is_file():
                raise ValueError("Expected a dedicated control window log")
            observers["pair"] = start([sys.executable, str(BENCH/"paired_status.py"), str(direct),
                                     str(browser_log), str(raw)], "pair")
        capture = start([sys.executable, str(BENCH/"wifi_motion.py"), "--host-file", str(host),
                         "--log", str(direct), "--capture-only"], "capture")
        # ExitStack now stops scan -> launch -> raw -> bag, in that order.
        stack.callback(stop_pose, pose)
        processes = dict(pose=pose, raw=capture, bag=rec, **mapping, **observers)
        # The replay uses the full 887-row run, including 81 rows following the gap.
        if args.replay:
            scan = start(["ros2", "bag", "play", str(HERE/"run06/bag"), "--disable-keyboard-controls",
                          "--topics", "/c1_live/scan", "/c1_live/front_range"], "scan")
            duration = 56
        else:
            time.sleep(2)
            states = {("FAULT", "ESTOP_ACTIVE")} if args.state == "locked" else {
                ("DISARMED", "BOOT"), ("DISARMED", "DISARM"), ("DISARMED", "ESTOP_RESET")}
            if browser_log and not raw.with_suffix(".matched").exists():
                raise RuntimeError("No identical status on the two existing connections")
            check_start(raw, args.boot, states)
            if any(proc.poll() is not None for proc in processes.values()):
                raise RuntimeError("Process stopped before C1 start")
            timing = ["--fast-retry", "--wait-for-mapper"] if mapping else []
            scan = start([sys.executable, str(BENCH.parent/"rplidar_c1/live_esp_frame.py"),
                          f"http://{ip}:8080/c1/scan", "--scan-step", "1", "--wait-for-recorder", *timing], "scan")
            duration = 600 if mapping else 180
        if not args.replay:
            processes["scan"] = scan
        failures = supervise(out, processes, time.monotonic() + duration, server)
        if args.replay:
            # Close the client first so that the mock server finalizes its report.
            capture.send_signal(signal.SIGINT)
            capture.wait(5)
            if server.wait(5) != 0 or scan.wait(5) != 0:
                raise RuntimeError("Incomplete local playback")
    return failures


def verify(out, failures):
    def read(folder):
        with gzip.open(folder / "status.ndjson.gz") as f:
            return list(map(json.loads, f))
    rows, original = read(out), read(HERE/"run06")
    assert len(rows) == len(original) == 887
    assert [r["status"] for r in rows] == [r["status"] for r in original]
    server = json.loads((out/"server.json").read_text())
    assert server["closed"] and server["sent"] == 887 and server["client_data_frames"] == 0
    assert set(failures) == {"pose"} and "not updated within 250 ms" in (out/"launch.log").read_text()
    i = max(range(1, len(rows)), key=lambda j: rows[j]["elapsed_ms"] - rows[j-1]["elapsed_ms"])
    delta = rows[i]["elapsed_ms"] - rows[i-1]["elapsed_ms"]
    assert delta > 250 and len(rows)-i == 81
    failed = failures["pose"]["time_ns"]
    data, _ = bag(out)
    assert len(data["/odom"]) == len(data["/tf"]) > 1000
    for m, tf in zip(data["/odom"], data["/tf"]):
        assert m.header == tf.header and m.pose.pose.orientation == tf.transform.rotation
    assert stamp(data["/odom"][-1]) < when(rows[i])
    tail = (pc_time_ns(rows[-1])-failed)/1e6
    assert tail > 3000
    from latency.probe_mcap import messages
    later = sum(t == "/c1_live/scan" and logged > failed
                for t, logged, _, _ in messages(out/"bag/bag_0.mcap"))
    assert later > 0
    return dict(raw_rows=len(rows), matching_source=True, client_frames=0, gap_ms=round(delta,3),
                gap_timer=rows[i]["capture_timing"], rows_after_gap=len(rows)-i,
                after_pose_exit_ms=round(tail,3), scans_received_after_pose_exit=later,
                odom_tf_pairs=len(data["/odom"]), pose_restarted=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--host-file", type=Path, help="Explicit live C1 request and read-only status")
    mode.add_argument("--replay", action="store_true", help="Local run06 timing test, no hardware")
    mode.add_argument("--simulate", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--boot", type=int)
    parser.add_argument("--state", choices=["locked", "disarmed"])
    args = parser.parse_args()
    out = args.out.resolve()
    if args.simulate:
        loopback.SOURCE = HERE / "run06/status.ndjson.gz"
        loopback.serve(out, None)
        sys.exit(0)
    if args.host_file and (args.boot is None or not args.state):
        parser.error("Confirm the current controller boot ID and expected stationary state")
    check_local(os.environ)
    if any(os.getenv(k) != v for k, v in UDP.items()):
        parser.error("Start via local_dds.py")
    if subprocess.check_output(["ros2", "node", "list", "--no-daemon"]).strip():
        parser.error("Choose an unused domain")
    out.mkdir()
    failures = run(out, args)
    if args.replay:
        result = json.dumps(verify(out, failures), indent=2)
        (out / "result.json").write_text(result + "\n")
        print(result)
    elif failures:
        sys.exit("Recording ended with errors. Review failure.json.")
