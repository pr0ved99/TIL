"""Local fixture: original control HTML, two WebSockets, independent raw log, EKF and TF."""

import argparse
import ast
from contextlib import ExitStack
import gzip
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import tempfile

import gi

gi.require_version("Soup", "3.0")
from gi.repository import GLib, Soup
import numpy as np

from amcl_replay import HERE, SRC, check_local, UDP, background
from analyze import bag, stamp
from run_split import BENCH, stop_pose, wait
from wifi_motion import Motion, pc_time_ns


def records():
    with gzip.open(SRC / "status.ndjson.gz") as f:
        rows = list(map(json.loads, f))
    k = int(np.argmax(np.diff([r["monotonic_ns"] for r in rows])))
    return rows[k - 72 : k + 112]


def fixture(folder, mode):
    text = (HERE.parents[3] / "03_Firmware/esp32_wifi_link/main/wifi_link_main.c").read_text()
    page = text.split("static const char PAGE[] =", 1)[1].split("static int status_json(", 1)[0]
    html = "".join(
        ast.literal_eval(l.strip().rstrip(";")) for l in page.splitlines() if l.strip().startswith('"')
    ).encode()
    assert b"ws.onmessage" in html and b"new WebSocket" in html
    loop = GLib.MainLoop()
    server = Soup.Server()
    rows = records()
    times = np.asarray([r["status"]["uptime_ms"] for r in rows])
    ideal = times - times[0]
    observed = np.array([r["elapsed_ms"] - rows[0]["elapsed_ms"] for r in rows])
    schedule = {
        "direct": observed if mode != "browser" else ideal,
        "browser": observed if mode != "direct" else ideal,
    }
    if mode == "both":
        schedule["browser"] = observed
    ws = {}
    control = []
    sent = {"browser": 0, "direct": 0}
    began = None

    def serve(server, message, path, query):
        if path == "/":
            message.set_status(200, None)
            message.set_response("text/html; charset=utf-8", Soup.MemoryUse.COPY, html)
        else:
            message.set_status(404, None)

    def connected(server, message, path, client):
        nonlocal began
        name = "browser" if message.get_request_headers().get_one("Origin") else "direct"
        if name in ws:
            raise RuntimeError("Unexpected third connection")
        ws[name] = client

        def recv(_, kind, payload):
            frame = payload.get_data().decode()
            control.append((name, frame))
            if name == "browser" and frame == "HELLO":
                (folder / "hello").touch()

        client.connect("message", recv)
        if len(ws) == 2:
            began = time.monotonic() + 0.35

    def emit():
        if began is None:
            return True
        elapsed = (time.monotonic() - began) * 1e3
        for name, client in ws.items():
            while sent[name] < len(rows) and elapsed >= schedule[name][sent[name]]:
                msg = rows[sent[name]]["status"]
                client.send_text(json.dumps(msg, separators=(",", ":")))
                sent[name] += 1
        if min(sent.values()) == len(rows):
            (folder / "complete.json").write_text(json.dumps(dict(sent=sent, client_messages=control)))
            return False
        return True

    server.add_handler("/", serve)
    server.add_websocket_handler("/ws", None, None, connected)
    server.listen_local(0, Soup.ServerListenOptions.IPV4_ONLY)
    (folder / "host").write_text("127.0.0.1:" + str(server.get_uris()[0].get_port()))
    GLib.timeout_add(1, emit)
    GLib.timeout_add_seconds(65, loop.quit)
    try:
        loop.run()
    except KeyboardInterrupt:
        pass


def run(work, folder, mode):
    primary, mirror, raw = work / "direct.gz", work / "ui.jsonl", work / "combined.gz"
    with ExitStack() as stack:

        def start(cmd, name):
            return stack.enter_context(background(cmd, folder / (name + ".log")))

        py = sys.executable
        simulator = start([py, __file__, str(work), "--simulate", "--mode", mode], "fixture")
        host = work / "host"
        wait(host.exists, simulator)
        assert host.read_text().startswith("127.0.0.1:")
        topics = "/wheel/odom /imu/data /joint_states /tf /tf_static /odom /tmr_motion/estimate".split()
        recorder = start(
            [
                "ros2",
                "bag",
                "record",
                "--disable-keyboard-controls",
                "-s",
                "mcap",
                "-o",
                str(work / "bag"),
                "--topics",
                *topics,
            ],
            "record",
        )
        wait(lambda: "Recording..." in (folder / "record.log").read_text(), recorder)
        pose = start(
            [
                "ros2",
                "launch",
                str(BENCH / "wifi_motion.launch.py"),
                "rviz:=false",
                "follow_log:=true",
                "status_log:=" + str(raw),
            ],
            "launch",
        )
        wait(lambda: "Waiting for new raw capture" in (folder / "launch.log").read_text(), pose)
        wait(
            lambda: all(
                f"Subscribed to topic '{k}'" in (folder / "record.log").read_text() for k in topics
            ),
            recorder,
        )
        browser = start(
            [py, str(BENCH / "status_view.py"), str(host), str(mirror), "--headless"], "window"
        )
        wait((work / "hello").exists, browser)
        pair = start([py, str(BENCH / "paired_status.py"), str(primary), str(mirror), str(raw)], "pair")
        capture = start(
            [
                py,
                str(BENCH / "wifi_motion.py"),
                "--host-file",
                str(host),
                "--log",
                str(primary),
                "--capture-only",
            ],
            "direct",
        )
        stack.callback(stop_pose, pose)
        wait((work / "complete.json").exists, simulator, 20)
        time.sleep(0.06)
        assert browser.poll() is None and pair.poll() is None
        assert (pose.poll() is None) == (mode != "both"), (folder / "launch.log").read_text()[-500:]
        stop_pose(pose)
        capture.send_signal(signal.SIGINT)
        capture.wait(4)
        assert pair.wait(5) == 0, (folder / "pair.log").read_text()
        mirror.with_suffix(".done").touch()
        assert browser.wait(5) == 0, (folder / "window.log").read_text()[-300:]
    evidence = json.loads((work / "complete.json").read_text())
    assert evidence["client_messages"] == [["browser", "HELLO"]], evidence

    def read(p):
        with gzip.open(p) as f:
            return list(map(json.loads, f))

    ui = [r for r in map(json.loads, mirror.read_text().splitlines()) if "status" in r]
    direct, combined = read(primary), read(raw)
    original = [r["status"] for r in records()]

    def gap(stream):
        assert [r["status"] for r in stream] == original
        return round(max(np.diff([r["monotonic_ns"] for r in stream])) / 1e6, 3)

    gaps = {
        k: gap(stream) for k, stream in (("direct", direct), ("browser", ui), ("combined", combined))
    }
    from audit_pair import audit

    report = audit(direct, ui, combined)
    assert report["missing_in_combined"] == 0 and report["identical_pairs"] == len(original)
    assert report["combined"]["over_limit"] == (1 if mode == "both" else 0)
    data, _ = bag(work)
    poses, tf = data["/odom"], data["/tf"]
    assert len(poses) == len(tf) > 0
    for p, tr in zip(poses, tf):
        assert p.header == tr.header and p.pose.pose.orientation == tr.transform.rotation
        a, b = p.pose.pose.position, tr.transform.translation
        assert (a.x, a.y, a.z) == (b.x, b.y, b.z)
    counts = {k: 0 for k in ("/wheel/odom", "/imu/data", "/joint_states")}
    motion = Motion()
    stopped = None
    for i, r in enumerate(combined):
        try:
            for k, m in motion.process(r, pc_time_ns(r)):
                if counts[k] < len(data[k]):
                    assert m == data[k][counts[k]]
                counts[k] += 1
        except ValueError as error:
            stopped = str(error)
            break
    assert all(0 < len(data[k]) == expected for k, expected in counts.items())
    assert bool(stopped) == (mode == "both")
    last = stamp(poses[-1]) - pc_time_ns(combined[73]) * 1e-9
    assert last < 0 if stopped else last > 5
    res = dict(
        comparison=report,
        mode=mode,
        source="SENSOR-LINK-19/run02",
        replayed=len(original),
        all_rows_equal=True,
        max_gap_ms=gaps,
        pose_stop=stopped,
        odom_tf_pairs=len(poses),
        last_pose_relative_to_burst_s=round(last, 3),
        inputs={k: len(data[k]) for k in counts},
        **evidence,
    )
    (folder / "result.json").write_text(json.dumps(res, indent=2) + "\n")
    print(res)


if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal.default_int_handler)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--mode", choices=("direct", "browser", "both"), required=True)
    p.add_argument("--simulate", action="store_true")
    args = p.parse_args()
    check_local(os.environ)
    if any(os.getenv(k) != v for k, v in UDP.items()):
        p.error("Use local_dds.py")
    if args.simulate:
        fixture(args.out, args.mode)
    else:
        if subprocess.check_output(["ros2", "node", "list", "--no-daemon"]).strip():
            p.error("Use an unused domain")
        args.out.mkdir()
        with tempfile.TemporaryDirectory() as tmp:
            run(Path(tmp), args.out.resolve(), args.mode)
