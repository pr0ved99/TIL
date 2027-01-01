"""Four-direction DV1 control pad. With no arguments this only previews targets."""
import argparse
from pathlib import Path
import queue
import threading
import time
import tkinter as tk

from ros2_local import LocalTwist, require
from ros2_turn import (BeginTimeout, Motion, StartNotSent, TURN_PLANS, ready,
                       recording_active, run, turn_plan)

# Physical input -> one direction for the entire press. No key roll-over.
PAD = {
    Motion.FORWARD: ("전진", "w", "Up", "↑", 0, 1),
    Motion.LEFT: ("좌회전", "a", "Left", "←", 1, 0),
    Motion.RIGHT: ("우회전", "d", "Right", "→", 1, 2),
    Motion.REVERSE: ("후진", "s", "Down", "↓", 2, 1),
}
KEYS = {key: motion for motion, (_, letter, arrow, *_) in PAD.items()
        for key in (letter, arrow.lower())}
BG, SURFACE, KEY, INK = "#0d1927", "#142539", "#233b56", "#f0f6ff"
MUTED, TEAL, AMBER, RED = "#b0c2d6", "#56e0c3", "#ffd081", "#ff9891"


def caption(parent, text, size=14, color=INK, *, bold=False, **kw):
    return tk.Label(parent, text=text, fg=color, bg=parent["bg"], bd=0,
                    font=("Noto Sans CJK KR", -size, "bold" if bold else "normal"), **kw)


class ManualPad:
    """All Tk calls stay on the main thread. Only a live press can start a worker."""

    def __init__(self, root, folder=None, source=None, action=run, *, only=None, seconds=2):
        self.root, self.folder, self.source, self.action = root, folder, source, action
        require(only is None or isinstance(only, Motion), "unknown direction")
        require(seconds == 2 or only is Motion.RIGHT, "five seconds requires right turn only")
        turn_plan(seconds, only or Motion.RIGHT)
        self.seconds = seconds
        self.only = only
        self.live = folder is not None
        self.boots = None
        self.enabled = not self.live
        self.down = set()
        self.pending_up = {}
        self.motion = None
        self.started = self.pulse = None
        self.stop = threading.Event()
        self.messages = queue.SimpleQueue()
        self.worker = None
        self.finished = False
        self.closing = False
        self.timer = None
        self._layout()
        root.bind("<KeyPress>", self._key_down)
        root.bind("<KeyRelease>", self._key_up)
        root.bind("<ButtonRelease-1>", lambda _: self._up("mouse"))
        root.bind("<FocusOut>", self._lost)
        root.bind("<Unmap>", self._lost)
        root.bind("<Destroy>", self._destroyed)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._paint()
        self._poll()

    def _layout(self):
        root = self.root
        root.title("DV1 · ROS 2 수동 주행" if self.live else "DV1 · 수동 주행 미리보기")
        root.configure(bg=BG, padx=22, pady=18)
        root.resizable(False, False)
        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", pady=(0, 14))
        caption(header, "궤도 수동 주행", 22, bold=True).pack(side="left")
        caption(header, "DV1   /   ROS 2", 13, MUTED).pack(side="left", padx=15)
        mode = "실물  ·  1회" if self.live else "미리보기  ·  송신 없음"
        if self.only:
            mode += f"  ·  {PAD[self.only][0]} 전용"
        badge = caption(header, mode,
                        13, BG, bold=True, padx=11, pady=5)
        badge.configure(bg=AMBER if self.live else TEAL)
        badge.pack(side="right")

        body = tk.Frame(root, bg=BG)
        body.pack(fill="x")
        pad = tk.Frame(body, bg=BG)
        pad.pack(side="left")
        for i in range(3):
            pad.grid_columnconfigure(i, minsize=114)
            pad.grid_rowconfigure(i, minsize=88)
        self.buttons = {}
        for direction, (title, letter, _, arrow, row, col) in PAD.items():
            b = caption(pad, f"{arrow}   {letter.upper()}\n{title}", 16, bold=True)
            b.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")
            b.bind("<ButtonPress-1>", lambda _, m=direction: self._press("mouse", m))
            b.bind("<Leave>", self._mouse_leave)
            self.buttons[direction] = b
        self.stop_button = caption(pad, "정지\nSpace", 15, RED, bold=True, cursor="hand2")
        self.stop_button.configure(bg="#4a2733")
        self.stop_button.grid(row=1, column=1, padx=4, pady=4, sticky="nsew")
        self.stop_button.bind("<ButtonPress-1>", lambda _: self._press("mouse", None))

        info = tk.Frame(body, bg=SURFACE, padx=17, pady=15, width=255, height=256)
        info.pack(side="right", padx=(20, 0))
        info.pack_propagate(False)
        self.direction = caption(info, "입력 대기", 20, bold=True)
        self.direction.pack(anchor="w", pady=(0, 9))
        caption(info, "궤도별 목표 속도  ·  CPS", 14, MUTED).pack(anchor="w")
        self.values = []
        for title in ("왼쪽", "오른쪽"):
            row = tk.Frame(info, bg=SURFACE)
            row.pack(fill="x", pady=2)
            caption(row, title, 16).pack(side="left")
            value = caption(row, "0", 24, TEAL, bold=True)
            value.pack(side="right")
            self.values.append(value)
        tk.Frame(info, height=1, bg=KEY).pack(fill="x", pady=9)
        self.limit = caption(info, f"지면 PI   ·   최대 {self.seconds}초", 14, bold=True)
        self.limit.pack(anchor="w")
        caption(info, "기동 15%   ·   PWM 상한 18%", 13, MUTED).pack(anchor="w")

        self.status = caption(root, "방향키나 버튼을 누르고 있는 동안 목표값을 표시해요.",
                              15, TEAL, bold=True, anchor="w", height=2)
        self.status.pack(fill="x", pady=(8, 0))
        if self.live:
            self.arm = tk.Button(root, text="조작 준비", command=self._arm, state="disabled",
                                 bg=KEY, fg=INK, activebackground=TEAL, activeforeground=BG,
                                 relief="flat", takefocus=False, font=("Sans", -15, "bold"))
            self.arm.pack(fill="x", pady=(0, 8))
            caption(root, "이상 시 즉시 S0 잠금 → S1 OFF   ·   한 방향만 한 번", 14, AMBER).pack(anchor="w")
        caption(root, "W A S D  /  방향키  /  마우스     ·     놓으면 종료     ·     Space 또는 Esc로 정지",
                13, MUTED).pack(anchor="w")

    def _paint(self):
        for motion, b in self.buttons.items():
            active = motion == self.motion
            available = self.enabled and self.only in (None, motion)
            b.configure(bg=TEAL if active else KEY if available else SURFACE,
                        fg=BG if active else INK if available else MUTED,
                        cursor="hand2" if available else "arrow")
        self.direction.configure(text=PAD[self.motion][0] if self.motion else
                                 "입력 대기" if self.enabled else "입력 잠금")
        goals = self.motion.goals if self.motion else (0, 0)
        for label, goal in zip(self.values, goals):
            label.configure(text=f"{goal:+d}" if goal else "0")

    def _arm(self):
        if self.boots and not self.down and not self.worker:
            self.enabled = True
            self.root.focus_set()
            self._paint()
            self.arm.configure(state="disabled")
            self.status.configure(text="한 방향을 눌러 유지하세요. 실제 정지 시 바로 놓으세요.", fg=TEAL)

    def _key_down(self, event):
        key = event.keysym.lower()
        token = event.keycode
        pending = self.pending_up.pop(token, None)
        if pending:
            # X11 can emit a release and repeat press at the same timestamp.
            self.root.after_cancel(pending[1])
            if event.time and pending[0] == event.time:
                return
            self._up(token)
        if key in ("space", "escape"):
            self._press(token, None)
        elif key in KEYS:
            # Keep a modified key down until its real release, even if a
            # modifier goes up first and subsequent repeats arrive unmodified.
            modified = event.state & 0x4D  # Shift, Ctrl, Alt, Super
            self._press(token, None if modified else KEYS[key])
        elif self.motion:
            self.cancel()

    def _key_up(self, event):
        token = event.keycode
        if token not in self.down or token in self.pending_up:
            return
        self.pending_up[token] = (event.time, self.root.after_idle(self._up, token))

    def _up(self, token):
        self.pending_up.pop(token, None)
        if token in self.down:
            self.down.remove(token)
            self.cancel()

    def _mouse_leave(self, event):
        if "mouse" in self.down:
            self.cancel()

    def _destroyed(self, event):
        if event.widget is self.root:
            self.stop.set()
            if self.timer is not None:
                self.root.after_cancel(self.timer)
            self._clear_input()

    def _lost(self, event):
        self.cancel()
        self._clear_input()

    def _clear_input(self):
        self.down.clear()
        for _, callback in self.pending_up.values():
            self.root.after_cancel(callback)
        self.pending_up.clear()

    def _press(self, token, motion):
        if motion is not None and token in self.down:
            return
        self.down.add(token)
        if motion is None or len(self.down) != 1 or self.only not in (None, motion):
            self.cancel()
            return
        if not self.enabled or self.worker:
            return
        self.motion = motion
        self.started = self.pulse = time.monotonic()
        self.status.configure(text=f"{PAD[motion][0]}  ·  " +
                              ("요청 중. 실제 정지 시 바로 놓으세요." if self.live else "목표값 미리보기"))
        if self.live:
            self.enabled = False
            self.worker = threading.Thread(target=self._drive, args=(self.boots, motion), daemon=False)
            self.worker.start()
        self._paint()

    def _held(self):
        if self.stop.is_set():
            return False
        now = time.monotonic()
        if (now - self.pulse > 0.14 or now - self.started >= self.seconds + 1.5
                or not recording_active(self.folder)):
            self.stop.set()
        return not self.stop.is_set()

    def _drive(self, boots, motion):
        try:
            require(self.only in (None, motion), "direction outside selected trial")
            result = self.action(self.folder, self.source, boots, self._held,
                                 lambda msg: self.messages.put((False, msg)),
                                 motion=motion, seconds=self.seconds)
            require(result in ("RELEASE", "TIME_LIMIT"), "missing stop confirmation")
            message = f"{result}  ·  정지 확인"
        except Exception as exc:
            print("DV1", repr(exc), flush=True)
            if isinstance(exc, StartNotSent):
                reason = "시작 요청 미전송"
            elif isinstance(exc, BeginTimeout):
                reason = "시작 기한 만료 (begin_timeout)"
            else:
                reason = "중단"
            message = f"{reason}  ·  정지 미확인  ·  즉시 S0 잠금 → S1 OFF"
        self.stop.set()
        self.messages.put((True, message))

    def cancel(self):
        if self.live:
            self.enabled = False
            if self.worker and not self.finished:
                self.stop.set()
                if self.motion:
                    self.status.configure(text="종료 요청  ·  S0 잠금 → S1 OFF", fg=AMBER)
        elif self.motion:
            self.status.configure(text="입력 종료  ·  모든 키와 버튼을 놓고 다시 선택하세요.")
        self.motion = None
        self._paint()

    def close(self):
        self.cancel()
        if self.worker and not self.finished:
            self.closing = True
        else:
            self.root.destroy()

    def _standby(self):
        try:
            current = ready(self.folder)
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            current = None
        if not current or current != self.boots:
            self.enabled = False
            self.boots = current
            self._paint()
        if not self.enabled:
            self.arm.configure(state="normal" if current and not self.down else "disabled")
            text = ("정지 확인  ·  입력을 놓고 조작 준비를 누르세요." if current else
                    "잠금  ·  연결, 전압과 2초 연속 정지 확인 중")
            self.status.configure(text=text, fg=AMBER)

    def _poll(self):
        self.timer = None
        now = time.monotonic()
        if self.worker:
            if now - self.pulse > 0.14:
                self.cancel()
            self.pulse = now
            while not self.messages.empty():
                self.finished, message = self.messages.get()
                self.cancel()
                self.status.configure(text=message, fg=TEAL if self.finished and
                                      message.endswith("정지 확인") else AMBER)
                if self.finished:
                    if self.closing:
                        self.root.destroy()
                    return
        elif self.live:
            if not recording_active(self.folder):
                self.root.destroy()
                return
            self._standby()
        elif self.motion and now - self.started >= self.seconds:
            self.cancel()
        self.timer = self.root.after(20 if self.worker or not self.live else 100, self._poll)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--operator", type=Path, metavar="CAPTURE",
                        help="enable one real motion with a fresh active combined recording")
    parser.add_argument("--only", choices=("w", "a", "s", "d"), type=str.lower,
                        help="limit this session to the direction of one key")
    parser.add_argument("--seconds", type=int, choices=tuple(TURN_PLANS), default=2,
                        help="output time limit (default 2, 5 requires --only d)")
    args = parser.parse_args()
    if args.seconds != 2 and args.only != "d":
        parser.error("--seconds 5 requires --only d")
    folder = args.operator
    local = None
    if folder is not None:
        require(recording_active(folder) and not (folder / "turn.jsonl").exists()
                and not list(folder.glob("trial-*.json")), "need a fresh recording")
        local = LocalTwist("manual")
    try:
        if local:
            time.sleep(0.4)
            local._exchange(0.0)
        root = tk.Tk()
        ManualPad(root, folder, local, only=KEYS.get(args.only), seconds=args.seconds)
        root.mainloop()
    finally:
        if local:
            local.close()


if __name__ == "__main__":
    main()
