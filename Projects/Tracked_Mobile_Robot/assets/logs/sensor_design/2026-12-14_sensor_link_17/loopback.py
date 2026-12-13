"""Send recorded status only on PC loopback, then leave the socket open and silent."""
import argparse
import gzip
import json
from pathlib import Path
import time

import gi
gi.require_version("Soup", "3.0")
from gi.repository import GLib, Soup

SOURCE = Path(__file__).resolve().parent.parent / "2026-12-13_sensor_link_11/status.ndjson.gz"


def serve(directory, seconds):
    with gzip.open(SOURCE, "rt") as source:
        rows = [row for row in map(json.loads, source) if "status" in row]
    begin = rows[0]["elapsed_ms"]
    if seconds:
        rows = [row for row in rows if row["elapsed_ms"] - begin <= seconds * 1000]
    loop = GLib.MainLoop()
    report = dict(sent=0, client_data_frames=0, closed=False)
    connections = []

    def receive(*args):
        report["client_data_frames"] += 1

    def connected(server, message, path, ws):
        connections.append(ws)
        ws.connect("message", receive)
        ws.connect("closed", closed)
        start = None

        def emit():
            nonlocal start
            if start is None:
                # Wait for the bag as well as the EKF before the first sample.
                log = (directory / "record.log").read_text()
                if not all(f"Subscribed to topic '{name}'" in log for name in
                           ("/wheel/odom", "/imu/data", "/joint_states", "/tf", "/tf_static", "/odom", "/tmr_motion/estimate")):
                    return True
                start = time.monotonic() + .2
            i = report["sent"]
            elapsed = (time.monotonic() - start) * 1000
            if ws.get_state() != Soup.WebsocketState.OPEN:
                return False
            if elapsed < rows[i]["elapsed_ms"] - begin:
                return True
            ws.send_text(json.dumps(rows[i]["status"], separators=(",", ":")))
            report["sent"] += 1
            if i + 1 == len(rows):
                report["silent_since_ns"] = time.time_ns()
                return False
            return True

        GLib.timeout_add(2, emit)

    def closed(*args):
        report.update(closed=True, closed_ns=time.time_ns())
        loop.quit()

    server = Soup.Server()
    server.add_websocket_handler("/ws", None, None, connected)
    server.listen_local(0, Soup.ServerListenOptions.IPV4_ONLY)
    port = server.get_uris()[0].get_port()
    with (directory / "host").open("x") as f:
        print(f"127.0.0.1:{port}", file=f)
    GLib.timeout_add_seconds(90, loop.quit)
    loop.run()
    if "silent_since_ns" in report and report["closed"]:
        report["disconnect_after_ms"] = round((report["closed_ns"]-report["silent_since_ns"])/1e6, 3)
    (directory / "server.json").write_text(json.dumps(report, indent=2)+"\n")
    assert report["sent"] == len(rows) and report["closed"] and report["client_data_frames"] == 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--seconds", type=float, default=None)
    args = parser.parse_args()
    serve(args.directory, args.seconds)
