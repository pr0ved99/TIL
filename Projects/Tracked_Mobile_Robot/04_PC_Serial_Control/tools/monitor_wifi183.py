"""Capture or replay TRK183 over read-only Wi-Fi. No USB connection required."""
import argparse
from contextlib import closing
import http.client
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time

from monitor_capture import Display, poll_esp, read_page, stamp
import monitor_c46 as mon
from wifi183 import COLUMNS, History


class WirelessDisplay(Display):
    def update(self, history, started, problem=""):
        # Backfill and empty replies never make an older TEL look fresh.
        with self.lock:
            self.phase = "WIFI"
            self.problem = problem or (history.problem if not history.tel else "")
            self.rows = history.rows[-320:]
            if not history.tel or problem:
                self.last = None
                return
            instant = started - (history.uptime - history.tel["esp_rx_ms"]) / 1000
            if self.last is None or self.identity != (history.segment, history.tel["stream_id"]):
                self.last = instant
            else:
                self.last = min(self.last, instant)
            self.identity = history.segment, history.tel["stream_id"]


def consume(history, entry):
    if "error" in entry:
        return False, entry["error"]
    try:
        return history.accept(entry["body"], entry["at"]), ""
    except ValueError as exc:
        return False, str(exc)


def record_page(history, raw, conn):
    sent = time.monotonic()
    entry = dict(path=history.url, idle_reference=history.idle_reference)
    try:
        entry["body"] = read_page(conn, entry["path"], 3072).decode("ascii")
    except (OSError, ValueError, http.client.HTTPException) as exc:
        entry["error"] = str(exc) or type(exc).__name__
    entry.update(at=stamp(), rtt_ms=round((time.monotonic()-sent)*1000, 1))
    print(json.dumps(entry, allow_nan=False), file=raw)
    more, problem = consume(history, entry)
    return entry["at"], more, problem


def poll_track183(stop, inbox, folder, *, host="192.168.0.17"):
    """Share one ESP socket with the USB monitor. Only live status enters its join."""
    history = History(folder)
    with (folder/"wire.jsonl").open("x", buffering=1, encoding="utf-8") as raw:
        def extra(conn):
            at, _, problem = record_page(history, raw, conn)
            if problem:
                print(at, "history", problem, flush=True)

        poll_esp(stop, inbox, folder, host=host, extra=extra)
    print("TEL", len(history.rows), "trials", len(history.trials),
          "before_start", history.before_start, "missing", history.missing-history.before_start,
          "invalid", history.errors, flush=True)


def capture(history, view, host, duration):
    start = time.monotonic()
    state = None
    with (closing(http.client.HTTPConnection(host, timeout=0.65)) as conn,
          (history.folder/"wire.jsonl").open("x", buffering=1, encoding="utf-8") as raw):
        while not duration or time.monotonic()-start < duration:
            sent = time.monotonic()
            at, more, problem = record_page(history, raw, conn)
            view.update(history, sent, problem)
            changed = (history.esp, history.segment, problem, history.missing, history.errors)
            if changed != state:
                print(at, "esp", history.esp, "segment", history.segment,
                      "before_start", history.before_start, "missing", history.missing-history.before_start,
                      "invalid", history.errors, problem, flush=True)
                state = changed
            interval = 0.5 if problem else 0.025 if more else 0.15
            time.sleep(max(0.01, interval-(time.monotonic()-sent)))


def replay(history, path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.endswith("\n"):
                entry = json.loads(line)
                history.idle_reference = entry.get("idle_reference") is True
                consume(history, entry)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="new capture directory")
    parser.add_argument("--host", default="192.168.0.17")
    parser.add_argument("--port", type=int, default=8746, help="localhost monitor")
    parser.add_argument("--duration", type=int, default=0, help="seconds, 0 until Ctrl+C")
    parser.add_argument("--idle-reference", action="store_true",
                        help="estimate current change only after 100 consecutive unpowered motor samples")
    parser.add_argument("--replay", type=Path, help="read an existing wire.jsonl offline")
    args = parser.parse_args()
    if args.duration < 0:
        parser.error("duration must be nonnegative")
    if args.replay and not args.replay.is_file():
        parser.error("missing wire.jsonl")
    history = History(args.folder, idle_reference=args.idle_reference)
    if args.replay:
        args.folder.mkdir(parents=True)
        replay(history, args.replay)
    else:
        view = WirelessDisplay()
        handler = view.handler(mon.page(columns=COLUMNS))
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
            args.folder.mkdir(parents=True)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            print("http://127.0.0.1:%d/" % server.server_port, flush=True)
            try:
                capture(history, view, args.host, args.duration)
            except KeyboardInterrupt:
                pass
            finally:
                server.shutdown()
    mon.save(history.rows, args.folder/"monitor", history.gyros, columns=COLUMNS)
    print("TEL", len(history.rows), "trials", len(history.trials),
          "before_start", history.before_start, "missing", history.missing-history.before_start,
          "invalid", history.errors, flush=True)


if __name__ == "__main__":
    main()
