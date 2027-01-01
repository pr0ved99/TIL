"""Bounded DV1 motion runner and the original right-turn-only operator window."""

from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime
from enum import Enum
import json
from pathlib import Path
import queue
import re
import subprocess
import threading
import time

from ros2_drive import RUN_WAIT_SECONDS, Drive, settings
from ros2_local import LocalTwist, require
from ros2_start import StartWindow
from ros2_zero import HOST, PLAN, ZERO, check_status, only_monitor, recording_active
from wifi183 import crc


class StartNotSent(ValueError):
    """The press ended or the initial ticket deadline passed before RUN."""


class BeginTimeout(ValueError):
    """The ESP32 expired the pending start before it could write BEGIN."""


class Motion(Enum):
    """Each run has one fixed Twist and one independently checked signed target."""

    FORWARD = (0.045, 0.0, 500, 500)
    REVERSE = (-0.045, 0.0, -500, -500)
    LEFT = (0.0, 0.39, -500, 500)
    RIGHT = (0.0, -0.39, 500, -500)

    @property
    def twist(self):
        linear, yaw, _, _ = self.value
        return (linear, 0.0, 0.0, 0.0, 0.0, yaw)

    @property
    def goals(self):
        return self.value[2:]

    @property
    def directions(self):
        return "".join("F" if goal > 0 else "R" for goal in self.goals)


TURN = Motion.RIGHT.twist
EXPECTED = "WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774"
TURN_PLANS = {2: EXPECTED, 5: "WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w50500508E30"}
HOLD_POLL_SECONDS = 0.005


def turn_plan(seconds, motion=Motion.RIGHT):
    require(type(seconds) is int and seconds in TURN_PLANS, "wrong turn duration")
    plan = TURN_PLANS[seconds]
    require(PLAN == EXPECTED and settings(plan)["seconds"] == seconds, "wrong plan")
    require(isinstance(motion, Motion), "unknown direction")
    if motion is Motion.RIGHT:
        return plan
    require(seconds == 2, "manual motion requires two seconds")
    body = plan[:3] + motion.directions + plan[5:34]
    return body + crc(body)


def ready(folder, now=None, *, window=None):
    """Only the current boot pair, two continuous seconds of idle and a live USB file."""
    with (folder / "status.jsonl").open("rb") as f:
        f.seek(max(0, (folder / "status.jsonl").stat().st_size - 48000))
        rows = [
            json.loads(line)
            for line in f.read().splitlines()[1:]
            if line.endswith(b"}")
        ]
    usb = (folder / "raw.bin").stat().st_mtime
    if now is None:
        now = time.time()
    anchor = time.monotonic()
    require(
        rows and recording_active(folder, now) and 0 <= now - usb < 0.5, "no monitor"
    )
    last = rows[-1]
    boots = last["boot_id"], last["pair41"]["stm"]
    require(all(boots) and not list(folder.glob("trial-*.json")), "not a new trial")
    previous = now
    for r in reversed(rows):
        at = datetime.fromisoformat(r["local_time"]).timestamp()
        require(0 <= previous - at < 0.45 and r["pair41"]["drive"], "stale status")
        check_status(r, boots)
        require(r["last_seq"] == last["last_seq"], "command changed")
        if window is not None:
            # Convert the existing HTTP receipt times once, before opening WS.
            window.observe(r, anchor - (now - at))
        if last["stm_t_ms"] - r["stm_t_ms"] >= 2000:
            return boots
        previous = at
    raise ValueError("waiting for idle")


def validate(d, wire, seconds=2, *, motion=Motion.RIGHT):
    """Whitelist the actual frame immediately before each write."""
    plan = turn_plan(seconds, motion)
    require(d.plan == plan, "unexpected drive profile")
    prefix = rf"b={d.boot},s={d.ws},q={d.q},"
    if d.closing:
        pattern = rf"BV,RELEASE,{prefix}sel=1"
    elif d.q == 1:
        pattern = rf"BV,DV1_RUN,{prefix}k=[1-9][0-9]*,v={re.escape(plan)}"
    else:
        left, right = motion.goals
        pattern = rf"BV,DV1_SET,{prefix}k=[1-9][0-9]*,sel=1,l={left},r={right},age=[0-9]{{1,2}}"
    require(re.fullmatch(pattern, wire), "unexpected outgoing frame")
    return wire


def active_status(x, boots, motion=Motion.RIGHT):
    p, k = x["pair41"], x["k1"]
    require(
        (x["boot_id"], p["stm"]) == boots
        and p["mode"] == "TRK183"
        and p["drive"]
        and p["state"] != "RESTART"
        and x["startup_state"] == "READY"
        and x["stm_connected"]
        and not x["stm_stale"]
        and x["stm_age_ms"] < 300
        and x["encoder_valid"]
        and x["state"] in ("ARMED", "DISARMED")
        and k["valid"]
        and k["age_ms"] < 300
        and k["state"] == "BOTH_HIGH"
        and all(10500000 <= k[key] <= 13000000 for key in ("j7_uv", "j8_uv"))
        and all(type(pwm) is int and abs(pwm) <= 180 and pwm * goal >= 0
                for pwm, goal in zip((x["left_pwm"], x["right_pwm"]), motion.goals)),
        "board guard",
    )


def moving_tick(status, view):
    """Require the same signed motion in telemetry and the control view."""
    if (status["state"] != "ARMED" or view["phase"] != "LINK"
            or view["state"] not in ("ACCEPTED", "APPLIED") or view["reason"] != "NONE"
            or view["goal"] != [500, -500] or not 0 < view["applied"] <= view["accepted"]
            or status["stm_t_ms"] != view["tick"]):
        return None
    values = tuple(status[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    if (values == tuple(view[k] for k in ("left", "right", "lc", "rc"))
            and values[0] > 0 > values[1] and values[2] > 0 > values[3]):
        return view["tick"]
    return None


def execute(ws, boots, source, held, note, display, *, seconds=2, drop_control=False,
            motion=Motion.RIGHT, window=None):
    """One reader, one command owner. Never read ahead or reconnect."""
    require(not drop_control or (seconds == 2 and motion is Motion.RIGHT),
            "disconnect test requires two seconds and right turn")
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="dv1-rx") as reader:
        return _execute(ws, boots, source, held, note, display, reader, seconds, drop_control,
                        motion, window if window is not None else StartWindow())


def _execute(ws, boots, source, held, note, display, reader, seconds, drop_control, motion, window):
    d = Drive(turn_plan(seconds, motion), observe_rejected_stop=not drop_control)
    start = time.monotonic()
    ticket_deadline = start + 0.7
    last_status = last_set = None
    telemetry = previous_tick = None
    dropped = False
    began = False

    def check_start_deadline(now):
        if now >= ticket_deadline:
            raise StartNotSent("no ticket")

    def send(wire):
        nonlocal began
        wire = validate(d, wire, seconds, motion=motion)
        if not began:
            # Encoding, ROS and the input check can use up the first offer.
            if not held():
                raise StartNotSent("released before BEGIN")
            now = time.monotonic()
            check_start_deadline(now)
            if not window.usable(now, note):
                return False
            ws.send(wire)
            began = True
            note(sent=wire, s41_ms=window.offer, estimated_age_ms=window.age_ms)
        else:
            ws.send(wire)
            note(sent=wire)
        return True

    def check_hold():
        if not d.closing and not held():
            if not began:
                raise StartNotSent("released before BEGIN")
            send(d.release())
            display("정지 요청 · S0 잠금 → S1 OFF")

    def receive():
        # A SET acknowledgement can arrive after button-up. Keep the same
        # read and its timeout alive, but let the command owner send RELEASE.
        check_hold()
        frame = reader.submit(ws.recv)
        while began and not d.closing and not wait([frame], timeout=HOLD_POLL_SECONDS).done:
            check_hold()
        return json.loads(frame.result())

    try:
        require(held(), "released before start")
        ws.send("HELLO")
        note(sent="HELLO")
        while not d.finished:
            require(time.monotonic() - start < seconds + 2.5, "stop not confirmed")
            x = receive()
            received = time.monotonic()
            note(received=x)
            now = time.monotonic()
            if not began:
                check_start_deadline(now)
            if x.get("source") == "STM_UART":
                if began:
                    active_status(x, boots, motion)
                else:
                    check_status(x, boots)
                    window.observe(x, received)
                last_status = now
                telemetry = x
                continue
            require(
                last_status is not None and now - last_status < 0.25, "stale status"
            )
            # Before BEGIN is committed, drive_view reports the empty session
            # (stm=control=0). Fail closed with the cause from our own RUN.
            if (began and d.q == 1 and not d.identity and x.get("kind") == "pv_state"
                    and x.get("phase") == "LINK_UNCONFIRMED"
                    and x.get("reason") == "begin_timeout" and x.get("source") == "ros2"
                    and x.get("boot") == d.boot and x.get("session") == d.ws
                    and x.get("owner") == d.ws and x.get("sel") == 1
                    and x.get("stm") == 0 and x.get("control") == 0):
                raise BeginTimeout("begin_timeout")
            require((x["boot"], x.get("stm", boots[1])) == boots, "boards changed")
            sample = None
            if x["kind"] == "pv_state":
                if not began:
                    require(x["phase"] == "WAIT" and not x["owner"], "control busy")
                    if not window.candidate(telemetry, x) or not window.usable(now, note):
                        continue
                if x["phase"] == "LINK_STOP":
                    display("출력 종료 · 놓고 S0 잠금 → S1 OFF")
                if drop_control and last_set is not None and not d.closing and x["phase"] == "LINK":
                    tick = moving_tick(telemetry, x)
                    if tick is not None:
                        require(x["accepted"] < d.q, "unknown target")
                    if tick is not None and previous_tick is not None and tick - previous_tick == 100:
                        # Validate the owner and session before retiring this socket.
                        # No new SET, no concurrent recv and no automatic reconnect.
                        require(d.update(x, None, time.time_ns()) is None, "unexpected command")
                        check_hold()
                        if not d.closing:
                            ws.shutdown()
                            dropped = True
                            note(control_dropped=True, ticks=[previous_tick, tick])
                            return "CONTROL_DROPPED"
                        continue
                    previous_tick = tick
                if (
                    not d.closing
                    and x["phase"] == ("LINK" if began else "WAIT")
                    and x.get("k44")
                    and d.q == d.last_ack
                    and (last_set is None or now - last_set >= 0.050)
                ):
                    if not held():
                        continue
                    expected = motion.twist if began else ZERO
                    sample = source._exchange(expected[5], linear=expected[0])
                    require(sample[1] == expected, "unexpected ROS sample")
                    note(stamp=sample[0], twist=sample[1])
                    if not held():
                        continue
            wire = d.update(x, sample, time.time_ns())
            if wire:
                if began and not d.closing and not held():
                    wire = d.release(replace_unsent_set=True)
                if not send(wire):
                    # Only an unsent RUN can be discarded. Keep the same
                    # socket, ticket observations and absolute deadline.
                    d = Drive(d.plan, observe_rejected_stop=not drop_control)
                    continue
                if d.rejected_set is not None:
                    display("속도 요청 거절 · S0 잠금 → S1 OFF")
                if d.q > 1 and not d.closing:
                    last_set = time.monotonic()
            if d.finished:
                require(x["reason"] in ("TIME_LIMIT", "RELEASE"), "abnormal stop")
                if d.rejected_set is not None:
                    note(rejected_set=d.rejected_set, rejected_release=d.rejected_release,
                         last_ack=d.last_ack)
                note(done=True, reason=x["reason"], applied=x["applied"])
                return x["reason"]
    finally:
        if began and not d.finished and not d.closing and not dropped:
            send(d.release())


def run(folder, source, boots, held, display, *, seconds=2, drop_control=False,
        motion=Motion.RIGHT):
    import websocket

    require(not drop_control or (seconds == 2 and motion is Motion.RIGHT),
            "disconnect test requires two seconds and right turn")
    start = time.monotonic()
    with (folder / "turn.jsonl").open("x", buffering=1) as log:

        def note(**fields):
            print(
                json.dumps(
                    dict(ms=round((time.monotonic() - start) * 1000), **fields),
                    separators=(",", ":"),
                    allow_nan=False,
                ),
                file=log,
            )

        try:
            note(pressed=datetime.now().astimezone().isoformat(), boots=boots,
                 seconds=seconds, plan=turn_plan(seconds, motion), drop_control=drop_control,
                 direction=motion.name)
            window = StartWindow()
            require(
                only_monitor() and ready(folder, window=window) == boots and held(),
                "preflight changed",
            )
            ws = websocket.create_connection(
                "ws://" + HOST + "/ws/ros2",
                timeout=RUN_WAIT_SECONDS,
                http_no_proxy=[HOST],
                redirect_limit=0,
                enable_multithread=True,
            )
            try:
                return execute(ws, boots, source, held, note, display,
                               seconds=seconds, drop_control=drop_control, motion=motion,
                               window=window)
            finally:
                ws.close(timeout=0.15)
        except Exception as exc:
            note(error=repr(exc))
            raise


def operator(folder, source, action=run, *, seconds=2, drop_control=False):
    """Tk owns the hold latch. The worker may consume it once and never re-arm."""
    import tkinter as tk

    turn_plan(seconds)
    require(not drop_control or seconds == 2, "disconnect test requires two seconds")
    root = tk.Tk()
    root.title("DV1 · ROS 2 · " + ("제어 연결 끊기 1회" if drop_control else "카펫 우회전 1회"))
    root.attributes("-topmost", True)
    root.configure(bg="#0d2438")
    root.resizable(False, False)
    for line in subprocess.check_output(
        ["xrandr", "--listmonitors"], text=True, timeout=1
    ).splitlines():
        m = re.search(r"(\d+)/\d+x(\d+)/\d+\+(\d+)\+(\d+)", line)
        if m and "*" in line:
            w, h, x, y = map(int, m.groups())
            root.geometry(f"+{x + w // 2 - 246}+{y + h - 248}")
            break
    label = tk.Label(
        root,
        text="USB 기록과 정지 상태 확인 중",
        bg="#0d2438",
        fg="white",
        width=39,
        font=("Sans", 14, "bold"),
        pady=12,
    )
    label.pack()
    button = tk.Label(
        root,
        text="잠금",
        bg="#c1cfda",
        fg="#0d2438",
        font=("Sans", 17, "bold"),
        pady=14,
    )
    button.pack(fill="x", padx=13)
    tk.Label(
        root,
        text=f"좌 +500 · 우 −500 CPS    |    출력 최대 {seconds}초\n"
        + ("회전 감지 후 연결 끊김 · 이상 시 즉시 S0 잠금" if drop_control
           else "놓거나 버튼을 벗어나면 종료 요청 · 이상 시 S0 잠금"),
        bg="#0d2438",
        fg="white",
        font=("Sans", 12),
        pady=12,
    ).pack()
    stop = threading.Event()
    messages = queue.SimpleQueue()
    boots = None
    started = None
    pulse = 0
    done = False

    def log(*msg):
        print(datetime.now().astimezone().isoformat(), *msg, flush=True)

    def held():
        now = time.monotonic()
        if now - pulse > 0.14 or now - started >= seconds + 1.5 or not recording_active(folder):
            stop.set()
        return not stop.is_set()

    def worker():
        try:
            reason = action(
                folder, source, boots, held, lambda msg: messages.put((False, msg)),
                seconds=seconds, drop_control=drop_control,
            )
            result = ("제어 연결 끊김 · 정지 미확인" if reason == "CONTROL_DROPPED"
                      else reason + " · 정지 확인")
        except Exception as exc:
            log("aborted", repr(exc))
            result = "중단 · 즉시 차단"
        stop.set()
        messages.put((True, result))

    def press(event):
        nonlocal started, pulse
        if not boots or started is not None or done:
            return
        started = pulse = time.monotonic()
        log("press", boots)
        label.configure(text="우회전 요청 · 실제 정지 시 바로 놓기")
        button.configure(bg="#ffdc83", text="회전 감지 시 연결 끊기" if drop_control
                         else "누르는 중 · 놓으면 종료")
        threading.Thread(target=worker, daemon=False).start()

    def cancel(event=None):
        if started is not None and not done:
            if not stop.is_set():
                stop.set()
                log("release")
            button.configure(bg="#ffdc83", text="S0 잠금 → S1 OFF")

    def close():
        if started is None or done:
            root.destroy()
        else:
            cancel()

    def tick():
        nonlocal boots, pulse, done
        if started is not None:
            if time.monotonic() - pulse > 0.14:
                cancel()
            pulse = time.monotonic()
            while not messages.empty():
                done, msg = messages.get()
                log(msg)
                label.configure(text=msg)
                button.configure(text="S0 잠금 → S1 OFF", bg="#ffdc83")
                if done:
                    root.after(14000, root.destroy)
                    return
            if stop.is_set():
                cancel()
        else:
            if not recording_active(folder):
                log("recorder ended")
                root.destroy()
                return
            try:
                current = ready(folder)
            except (ValueError, KeyError, OSError, TypeError):
                current = None
            if current != boots:
                log("ready", current)
                boots = current
            label.configure(
                text="구역·실제 정지 확인 후에만"
                if boots
                else "잠금 · 전압과 2초 연속 정지 대기"
            )
            button.configure(
                bg="#38c9ad" if boots else "#c1cfda",
                text=(("우회전 · 연결 끊기 시험" if drop_control
                       else "ROS 2 우회전 · 누르고 유지") if boots else "구동 불가"),
            )
        root.after(20 if started is not None else 100, tick)

    button.bind("<ButtonPress-1>", press)
    button.bind("<Leave>", cancel)
    root.bind("<ButtonRelease-1>", cancel)
    root.bind("<FocusOut>", cancel)
    root.bind("<Unmap>", cancel)
    root.bind("<Escape>", cancel)
    root.bind("<space>", cancel)
    root.protocol("WM_DELETE_WINDOW", close)
    root.after(50, tick)
    try:
        root.mainloop()
    finally:
        stop.set()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--operator", action="store_true")
    parser.add_argument("--drop-control", action="store_true",
                        help="two-second test only, disconnect once after confirmed motion")
    parser.add_argument("--seconds", type=int, choices=tuple(TURN_PLANS), default=2,
                        help="STM32 output limit for this turn only (default 2)")
    args = parser.parse_args()
    if args.drop_control and args.seconds != 2:
        parser.error("--drop-control requires --seconds 2")
    if not args.operator:
        parser.exit(message="Offline. No ROS or robot connection.\n")
    require(
        recording_active(args.folder)
        and not (args.folder / "turn.jsonl").exists()
        and not list(args.folder.glob("trial-*.json")),
        "need a fresh recording",
    )
    local = LocalTwist("turn")
    try:
        time.sleep(0.4)
        local._exchange(0.0)
        operator(args.folder, local, seconds=args.seconds, drop_control=args.drop_control)
    finally:
        local.close()
