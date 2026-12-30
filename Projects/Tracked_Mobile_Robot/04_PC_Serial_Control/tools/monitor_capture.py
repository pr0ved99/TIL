"""One read-only ST-LINK session with an optional ESP32 status feed on the same bench."""
from contextlib import ExitStack, closing
from datetime import datetime
import gzip
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import select
import threading
import time

from record_adc import open_receiver


def stamp():
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def read_page(conn, path, limit):
    """One bounded GET. Reuse a complete response's connection until the peer closes it."""
    try:
        conn.request("GET", path, headers={"Connection": "keep-alive"})
        with conn.getresponse() as reply:
            if reply.status != 200:
                raise ValueError(f"HTTP {reply.status}")
            data = reply.read(limit + 1)
            if len(data) > limit:
                raise ValueError("oversized ESP response")
            if reply.length:
                raise ValueError("truncated ESP response")
            return data
    except (OSError, ValueError, http.client.HTTPException):
        # Discard any partial transaction. The next scheduled poll reconnects.
        conn.close()
        raise


def poll_esp(stop, inbox, folder, *, host="192.168.0.17", extra=None):
    with (closing(http.client.HTTPConnection(host, timeout=0.65)) as conn,
          (folder/"status.jsonl").open("x", buffering=1) as stream,
          (folder/"wifi.log").open("x") as log):
        while not stop.is_set():
            start = time.monotonic()
            try:
                msg = json.loads(read_page(conn, "/api/status", 8192))
                if not isinstance(msg, dict) or msg.get("source") != "STM_UART":
                    raise ValueError("unexpected status")
                msg["local_time"] = stamp()
                print(json.dumps(msg, separators=(",", ":")), file=stream)
                inbox.put(msg)
            except (ValueError, OSError, http.client.HTTPException) as error:
                print(stamp(), error, file=log, flush=True)
            else:
                if extra and not stop.is_set():
                    extra(conn)
            stop.wait(max(0.05, 0.15 - (time.monotonic() - start)))


class Display:
    def __init__(self):
        self.rows = []
        self.adc = []
        self.phase = "WAIT"
        self.last = None
        self.problem = ""
        self.blocked = ""
        self.current_age = self.pending_at = self.temp_at = self.boot = None
        self.lock = threading.Lock()

    def accept(self, monitor, at, line, received):
        """Publish one consistent view of the parser, including failures with no new row."""
        with self.lock:
            before = monitor.issues
            row = monitor.usb(at, line)
            if monitor.adc is not None:
                self.adc = monitor.adc.events
            self.problem, self.boot = monitor.problem, monitor.boot
            self.current_age = monitor.current_age
            tag = line.partition(b",")[0]
            if tag == b"CURRENT_ADC":
                self.pending_at = received
            if tag == b"ENC_SELF_TEST":
                self.last = self.temp_at = self.pending_at = None
                self.blocked = "restart" if self.boot > 1 else ""
            elif monitor.adc is not None and monitor.adc.stopped:
                self.blocked = "fault"
            elif row:
                self.rows.append(row)
                # A late K1 completes the group but cannot make CURRENT_ADC younger.
                self.last, self.blocked = self.pending_at, ""
                if "temp_ms" in row:
                    self.temp_at = self.last
            elif monitor.issues != before and tag in (b"CURRENT_ADC", b"TEMP_AVG", b"K1"):
                self.blocked = "invalid"
            return row

    def snapshot(self):
        with self.lock:
            now = time.monotonic()
            age = None if self.last is None else (now - self.last) * 1000
            temp_age = None if self.temp_at is None else (now - self.temp_at) * 1000
            adc = [e for e in self.adc[-32:] if e["boot"] == self.boot]
            return dict(rows=self.rows[-320:], adc=adc, phase=self.phase, age=age,
                        temp_age=temp_age, blocked=self.blocked, current_age=self.current_age,
                        problem=self.problem)

    def handler(self, html):
        view = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/":
                    body, mime = html.encode(), "text/html"
                elif self.path == "/data":
                    body = json.dumps(view.snapshot(), allow_nan=False).encode()
                    mime = "application/json"
                else:
                    return self.send_error(404)
                self.send_response(200)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Type", mime+"; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        return Handler


def capture(fd, folder, monitor, display, duration=300, poll=poll_esp):
    """Only the USB reader updates the join. The HTTP worker never touches the serial port."""
    stop, inbox = threading.Event(), queue.SimpleQueue()
    worker = threading.Thread(target=poll, args=(stop, inbox, folder), daemon=True)
    if monitor.adc is not None:
        display.adc = monitor.adc.events
    with ((folder/"raw.bin").open("xb", buffering=0) as raw,
          (folder/"rx.time").open("x", buffering=1) as timing,
          gzip.open(folder/"reads.time.gz", "xt") as chunks):
        display.phase = "USB"
        print("opened", stamp(), file=timing)
        print(stamp(), "ST-LINK opened", flush=True)
        worker.start()
        line_no, buffer = 0, b""
        end = time.monotonic() + duration
        try:
            while time.monotonic() < end:
                if not select.select([fd], [], [], .15)[0]:
                    continue
                try:
                    data = os.read(fd, 8192)
                except BlockingIOError:
                    continue
                except OSError as exc:
                    print(stamp(), exc, flush=True)
                    break
                if not data:
                    break
                received, at = time.monotonic(), stamp()
                raw.write(data)
                print(at, len(data), file=chunks)
                while not inbox.empty():
                    monitor.status(inbox.get())
                *lines, buffer = (buffer + data).split(b"\n")
                if len(buffer) > 4096:
                    monitor.fail("USB fragment")
                    buffer = b""
                for line in lines:
                    line_no += 1
                    print(at, line_no, file=timing)
                    row = display.accept(monitor, at, line + b"\n", received)
                    if row and len(display.rows) % 50 == 1:
                        print(at, row, flush=True)
        finally:
            stop.set()
            if buffer and monitor.adc is not None:
                monitor.adc.feed(stamp(), buffer, monitor.boot, monitor.known)
            print("closed", stamp(), file=timing)
            display.phase = "END"
            worker.join(2)


def serve(folder, port, monitor, html, save, wait=600, *, poll=poll_esp):
    view = Display()
    with ThreadingHTTPServer(("127.0.0.1", port), view.handler(html)) as server:
        folder.mkdir(parents=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print(stamp(), f"http://127.0.0.1:{port}/ waiting for ST-LINK", flush=True)
        end = time.monotonic() + wait
        try:
            while time.monotonic() < end:
                devices = list(Path("/dev/serial/by-id").glob("usb-STMicroelectronics_STM32_STLink*"))
                if len(devices) > 1:
                    raise RuntimeError("multiple ST-LINK devices")
                if not devices:
                    time.sleep(.05)
                    continue
                with ExitStack() as port_stack:
                    fd = open_receiver(devices[0], port_stack)
                    capture(fd, folder, monitor, view, poll=poll)
                break
        finally:
            view.phase = "END"
            if view.rows or view.adc:
                save(view.rows, folder/"monitor", monitor.gyro_records, monitor.adc)
            print(stamp(), "finished", len(view.rows), "rows", monitor.issues, "issues", flush=True)
            server.shutdown()
