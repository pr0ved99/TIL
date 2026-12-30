"""One operator-confirmed, zero-only ROS 2 handoff after the DV1 2 s browser run.

No socket on import. The only source of speed is a freshly stamped, local ROS
zero, checked again after conversion. No retry, cached speed or general sender.
"""

from collections import deque
from datetime import datetime
import json
from math import ceil
import os
from pathlib import Path
import re
import subprocess
import time
import uuid

from ros2_drive import Drive, stamped

PLAN = "WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774"
HOST = "192.168.0.17"
ZERO = (0.0,) * 6
OFFER_BY_MS = 9000
CLICK_SECONDS = 5
RECORDER_IDLE_SECONDS = 3


def require(ok, why):
    if not ok:
        raise ValueError(why)


def recording_active(folder, now=None):
    """Follow the combined recorder's lifetime, including disconnect and crash."""
    try:
        with (folder / "rx.time").open("rb") as timing:
            stat = os.fstat(timing.fileno())
            if not timing.readline(80).startswith(b"opened "):
                return False
            timing.seek(max(0, stat.st_size - 128))
            if b"closed " in timing.read():
                return False
    except OSError:
        return False
    age = (time.time() if now is None else now) - stat.st_mtime
    return 0 <= age < RECORDER_IDLE_SECONDS


def check_status(x, boots, idle=True):
    pair, k = x["pair41"], x["k1"]
    require(
        (x["boot_id"], pair["stm"]) == boots
        and pair["mode"] == "TRK183"
        and x["startup_state"] == "READY"
        and x["stm_connected"]
        and not x["stm_stale"]
        and x["stm_age_ms"] < 300
        and x["encoder_valid"],
        "stale or changed boards",
    )
    require(
        k["valid"]
        and k["age_ms"] < 300
        and k["state"] == "BOTH_HIGH"
        and all(10500000 <= k[field] <= 13000000 for field in ("j7_uv", "j8_uv")),
        "voltage changed",
    )
    require(
        not any(x[field] for field in ("left_pwm", "right_pwm", "left_cps", "right_cps")),
        "motion reported",
    )
    require(x["state"] in ("DISARMED", "ARMED"), "fault or estop")
    if idle:
        require(
            pair["state"] == "MATCH" and x["state"] == "DISARMED" and not x["encoder_arm_valid"],
            "not idle",
        )


def browser_ready(folder, now=None, *, offered=False):
    """The current recording must contain exactly one completed browser trial."""
    (path,) = folder.glob("trial-*.json")
    trial = json.loads(path.read_text())
    begin, end, proof = trial["dv1_begin"], trial["stm_result"], trial["dv1_feedback"]
    require(
        begin["owner"] == proof["owner"] == "browser"
        and begin["control"] == proof["control"]
        and ",G,I,150,180,100,200,150,150,180,100,200,150,250,02,AUT,AUT," in begin["wire"]
        and end["gd_reason"] == "time"
        and 2000 <= end["gd_off"] - end["gd_on"] <= 2010
        and end["gd_updates"]
        and end["gd_last_l_count"] > 0 > end["gd_last_r_count"]
        and proof["state"] == "STOPPED"
        and proof["end_reason"] == "TIME_LIMIT"
        and proof["accepted_seq"] >= proof["applied_seq"] > 0
        and trial["dv1_set"]["targets"] == [500, -500],
        "browser run incomplete",
    )
    boots = trial["esp_boot"], trial["stm_boot"]
    with (folder / "status.jsonl").open("rb") as src:
        src.seek(max(0, os.fstat(src.fileno()).st_size - 16000))
        rows = [json.loads(line) for line in src.read().splitlines()[1:] if line.endswith(b"}")]
    a, b = rows[-2:]
    usb_at = (folder / "raw.bin").stat().st_mtime
    if now is None:
        # The USB logger may write during the trial/status reads.
        now = time.time()
    # Only the first offer needs to fit in the 9 s after PWM off. Once shown,
    # the prompt has its own monotonic timer, still bounded by the board clock.
    latest_ms = OFFER_BY_MS + (1000 * CLICK_SECONDS if offered else 0)
    for r in (a, b):
        check_status(r, boots)
        require(
            0 <= now - datetime.fromisoformat(r["local_time"]).timestamp() < 0.8
            and r["last_seq"] == proof["tx"]
            and 500 <= r["stm_t_ms"] - end["gd_off"] <= latest_ms,
            "outside handoff window",
        )
    require(
        a["stm_t_ms"] < b["stm_t_ms"] and all(a[k] == b[k] for k in ("left_count", "right_count")),
        "not stationary",
    )
    require(0 <= now - usb_at < 0.5, "USB ended")
    return boots, begin["control"], trial["dv1_ws_set"]["ws_session"]


def seconds_left(exposed, now):
    """Return the visible countdown. Expiry must also block a queued click."""
    elapsed = now - exposed
    require(0 <= elapsed < CLICK_SECONDS, "click expired")
    return ceil(CLICK_SECONDS - elapsed)


class ZeroOnly:
    """Run, apply one zero, release, wait for the independent stop proof."""

    def __init__(self, boots, prior, browser_ws):
        self.drive = Drive(PLAN)
        self.boots, self.prior, self.browser_ws = boots, prior, browser_ws
        self.proven = False

    def update(self, x, sample, now_ns):
        d = self.drive
        require(
            (x["boot"], x.get("stm", self.boots[1])) == self.boots and x["session"] > self.browser_ws,
            "session mismatch",
        )
        if x["kind"] == "pv_ack":
            return d.update(x, None, now_ns)
        require(
            x["kind"] == "pv_state"
            and x["fresh"]
            and x.get("drive")
            and x.get("dv1")
            and not any(x[k] for k in ("left", "right", "lc", "rc")),
            "not ready or moving",
        )
        if not d.q:
            require(x["phase"] == "WAIT" and not x["owner"], "not released")
        elif x["phase"] != "OPENING":
            require(
                x["control"] == self.prior + 1
                and x["source"] == "ros2"
                and x["owner"] == x["session"]
                and x["goal"] == [0, 0],
                "unexpected owner or goal",
            )
        if sample is not None:
            require(sample[1] == ZERO and 0 <= now_ns - sample[0] < 100_000_000, "fresh zero only")
        request = d.update(x, sample if d.q < 2 else None, now_ns)
        if d.finished:
            require(
                self.proven
                and d.q == d.last_ack == 3
                and x["reason"] == "RELEASE"
                and x["accepted"] == x["applied"] == 1,
                "incomplete zero release",
            )
        elif (
            not request
            and not d.closing
            and d.q == d.last_ack == 2
            and x["phase"] == "LINK"
            and x["accepted"] == x["applied"] == 1
        ):
            self.proven = True
            request = d.release()
        return request

    def validate(self, wire):
        d = self.drive
        prefix = rf"b={d.boot},s={d.ws},q={d.q},"
        if d.q == 1:
            pattern = rf"BV,DV1_RUN,{prefix}k=[1-9][0-9]*,v={PLAN}"
        elif d.q == 2 and not d.closing:
            pattern = rf"BV,DV1_SET,{prefix}k=[1-9][0-9]*,sel=1,l=0,r=0,age=[0-9]{{1,3}}"
        else:
            pattern = rf"BV,RELEASE,{prefix}sel=1"
        require(re.fullmatch(pattern, wire), "blocked outbound frame")
        return wire


class LocalZero:
    """Use a unique volatile topic. Both publisher and subscriber are local."""

    def __init__(self):
        import rclpy
        from geometry_msgs.msg import TwistStamped
        from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy

        require(
            os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") == "LOCALHOST"
            and not os.environ.get("ROS_STATIC_PEERS"),
            "use localhost discovery",
        )
        self.ros, self.msg = rclpy, TwistStamped
        rclpy.init(args=[])
        topic = "/tmr_zero_" + uuid.uuid4().hex
        qos = QoSProfile(
            depth=1, reliability=ReliabilityPolicy.BEST_EFFORT, durability=DurabilityPolicy.VOLATILE
        )
        self.source = rclpy.create_node("tmr_zero_source")
        self.sink = rclpy.create_node("tmr_zero_receiver")
        self.samples = deque(maxlen=1)
        self.pub = self.source.create_publisher(TwistStamped, topic, qos)
        self.sub = self.sink.create_subscription(
            TwistStamped, topic, lambda m: self.samples.append(stamped(m)), qos
        )

    def sample(self):
        require(
            self.sub.get_publisher_count() == self.pub.get_subscription_count() == 1,
            "unexpected ROS graph",
        )
        msg = self.msg()
        msg.header.stamp = self.source.get_clock().now().to_msg()
        self.samples.clear()
        self.pub.publish(msg)
        self.ros.spin_once(self.sink, timeout_sec=0.02)
        require(
            self.samples and self.samples[0] == stamped(msg) and self.samples[0][1] == ZERO,
            "no matching zero",
        )
        return self.samples.popleft()

    def close(self):
        self.sink.destroy_node()
        self.source.destroy_node()
        self.ros.try_shutdown()


def execute(folder, source, link, ws):
    """One connection with a wall-clock bound even if messages never arrive."""
    session = ZeroOnly(*link)
    d = session.drive
    start = time.monotonic()
    last_status = None
    with (folder / "zero.jsonl").open("x", buffering=1) as log:

        def note(**items):
            print(
                json.dumps(
                    dict(elapsed_ms=round(1000 * (time.monotonic() - start)), **items),
                    separators=(",", ":"),
                ),
                file=log,
            )

        try:
            ws.send("HELLO")
            note(sent="HELLO")
            while not d.finished:
                require(time.monotonic() - start < 1.9, "session timeout")
                x = json.loads(ws.recv())
                note(received=x)
                if x.get("source") == "STM_UART":
                    check_status(x, session.boots, idle=not d.q)
                    last_status = time.monotonic()
                    continue
                if x["kind"] == "pv_state" and not d.q:
                    if not last_status or not x.get("k44"):
                        require(time.monotonic() - start < 0.5, "no start ticket")
                        continue
                require(last_status and time.monotonic() - last_status < 0.25, "stale status")
                sample = None
                if x["kind"] == "pv_state" and x.get("k44") and d.q == d.last_ack and d.q < 2:
                    sample = source.sample()
                    note(stamp=sample[0], twist=sample[1])
                line = session.update(x, sample, time.time_ns())
                if line:
                    ws.send(session.validate(line))
                    note(sent=line)
            note(done=True)
        finally:
            end = d.release()
            if end:
                ws.send(session.validate(end))
                note(sent=end, cleanup=True)


def only_monitor():
    lines = subprocess.check_output(
        ["ss", "-Hntp", "state", "established", "dst", HOST + ":80"], timeout=0.3, text=True
    ).splitlines()
    return len(lines) == 1 and '"python3"' in lines[0]


def operator(folder, source):
    """Show a short-lived manual button only after browser release and close."""
    import tkinter as tk
    import websocket

    require(
        not list(folder.glob("trial-*.json")) and not (folder / "zero.jsonl").exists(),
        "start the observer before the browser trial",
    )
    root = tk.Tk()
    root.title("DV1 · ROS 2")
    root.attributes("-topmost", True)
    root.resizable(False, False)
    root.configure(bg="#0d2438")
    label = tk.Label(
        root,
        text="브라우저 2초 정지 확인 대기",
        font=("Sans", 15, "bold"),
        bg="#0d2438",
        fg="white",
        pady=10,
        width=32,
    )
    label.pack()
    button = tk.Button(
        root,
        text="ROS 2  ·  0만 전송",
        font=("Sans", 16, "bold"),
        takefocus=False,
        state="disabled",
        bg="#38c9ad",
        activebackground="#6cdfbc",
        pady=9,
    )
    button.pack(fill="x", padx=13, pady=(0, 12))
    # Do not cover the browser or take focus during the run.
    root.withdraw()
    exposed = None
    expected = None

    def log(*args):
        print(datetime.now().astimezone().isoformat(timespec="milliseconds"), *args, flush=True)

    def finish(text):
        log(text)
        button.destroy()
        label.configure(text=text + "\nS0 잠금 → S1 OFF", fg="#ffdc83")
        root.deiconify()
        root.after(14000, root.destroy)

    def click():
        button.configure(state="disabled")
        label.configure(text="속도 0 적용과 반납 확인 중")
        root.update_idletasks()
        try:
            seconds_left(exposed, time.monotonic())
            require(only_monitor(), "another connection")
            require(expected == browser_ready(folder, offered=True), "different run")
            require(recording_active(folder), "recorder ended")
            seconds_left(exposed, time.monotonic())
            log("operator confirmed")
            ws = websocket.create_connection(
                "ws://" + HOST + "/ws/ros2", timeout=0.3, http_no_proxy=[HOST], redirect_limit=0
            )
            try:
                execute(folder, source, expected, ws)
            finally:
                ws.close(timeout=0.15)
        except Exception as exc:
            log("aborted", repr(exc))
            finish("중단 · 재시도 금지")
        else:
            finish("속도 0 · 정지 확인 · 반납 완료")

    def check():
        nonlocal expected, exposed
        if not button.winfo_exists():
            return
        if not recording_active(folder):
            if exposed is None:
                log("recorder ended or inactive before offer")
                root.destroy()
            else:
                finish("기록 종료 · 중단")
            return
        try:
            link = browser_ready(folder, offered=exposed is not None)
            if not only_monitor():
                raise ValueError("waiting for tab close")
        except (ValueError, KeyError, OSError, IndexError, subprocess.SubprocessError) as exc:
            if exposed is not None:
                log("eligibility lost", repr(exc))
                finish("조건 해제 · 중단")
                return
        else:
            if exposed is None:
                expected = link
                label.configure(text=f"실제 정지 확인 후 한 번만 · {CLICK_SECONDS}초")
                # Keep the one-shot prompt in reach without covering the active test.
                for monitor in subprocess.check_output(
                    ["xrandr", "--listmonitors"], text=True
                ).splitlines():
                    m = re.search(r"(\d+)/\d+x(\d+)/\d+\+(\d+)\+(\d+)", monitor)
                    if m and "*" in monitor:
                        w, h, x, y = map(int, m.groups())
                        root.geometry(f"+{x + w // 2 - 215}+{y + h // 2 - 85}")
                        break
                root.deiconify()
                root.lift()
                root.update_idletasks()
                exposed = time.monotonic()
                button.configure(state="normal", command=click)
                log("ready for operator", link)
            elif link != expected:
                finish("시험 정보 변경 · 중단")
                return
            else:
                try:
                    left = seconds_left(exposed, time.monotonic())
                except ValueError:
                    finish("입력 시간 종료")
                    return
                label.configure(text=f"실제 정지 확인 후 한 번만 · {left}초")
        root.after(100, check)

    root.after(100, check)
    print("waiting for one browser trial", flush=True)
    root.mainloop()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="fresh combined USB + Wi-Fi monitor directory")
    parser.add_argument(
        "--operator", action="store_true", help="allow one manually triggered zero-only session"
    )
    args = parser.parse_args()
    if not args.operator:
        parser.exit(message="Offline. No ROS 2 or WebSocket connection.\n")
    local = LocalZero()
    try:
        time.sleep(0.4)
        local.sample()
        operator(args.folder, local)
    finally:
        local.close()
