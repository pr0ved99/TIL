"""Opt-in ROOM-02 action tests with two native C processes and no robot endpoint."""
import json
import os
from pathlib import Path
import sys

import pytest

from test_track183 import boards, bridge, driver, gate, old, profile  # noqa: F401
from test_pi_panel import wire

BENCH = Path(__file__).resolve().parents[3]/"05_ROS2_Integration/bench/nav2_first_goal"
sys.path.insert(0, str(BENCH))
from drive_wire import decode_set
import goal60
from nav2_goal_session import GoalSession, ZERO
from ros2_drive import MM_PER_COUNT

MS = 1_000_000
FIRST = 320  # The fixture provides matched boards and a fresh start ticket at boot +320 ms.


class NativeSession:
    """The Gazebo executor advances both hosts on one 5 ms simulation clock."""

    def __init__(self, pair):
        self.stm, self.esp = pair
        self.pc = GoalSession(wire(dirs="FF", seconds=20, cap=(180, 180)))
        self.goal = self.outcome = self.start_ns = None
        self.abort_requested = False
        self.tick = FIRST
        self.queued, self.replies = [], []
        self.targets = {0: (0, 0)}
        self.applied = 0
        self.pwm = (0, 0)
        self.fraction = [0, 0]
        self.encoder = [0, 0]  # signed forward counts, before the right timer inversion
        self.log = dict(ws=[], uart=[], feedback=[], views=[], pwm=[], published=[])

    def attach(self, node, gate, out):
        self.path = out/"session.json"
        self.gate = gate
        self.clock = lambda: node.get_clock().now().nanoseconds
        self.timer = node.create_timer(.005, self.poll)

    def start(self, goal):
        self.start_ns = self.clock()
        self.goal = goal
        self.log.update(goal=goal, accepted_ns=self.start_ns)
        self.esp(FIRST+549, "^")  # Select the ROS owner slot on the ESP32 host.
        view = old.snapshot(self.esp, FIRST+550, 2)
        self.log["idle"] = view
        self.transmit(self.begin(goal, view))
        self.step()

    def begin(self, goal, view):
        return self.pc.start(goal, view, FIRST*MS)

    def receive(self, view):
        return self.pc.receive(view, self.tick*MS)

    def write_frame(self, frame, source):
        line, = self.esp(self.tick+550, "~2"+frame)
        ack = json.loads(line)
        self.log["ws"].append([self.tick-FIRST, frame, ack["q"], ack["accepted"], source])
        return ack

    def transmit(self, frame, source=None):
        if frame is None:
            return
        if self.receive(self.write_frame(frame, source)) is not None:
            raise RuntimeError("unexpected reply to a synchronous host ACK")

    def applied_pair(self):
        # Mock CCR zero always overrides the last applied sequence.
        goals = self.targets[self.applied]
        return tuple(g if p*g > 0 else 0 for g, p in zip(goals, self.pwm))

    def step(self):
        t = self.tick
        elapsed = t-FIRST
        outgoing = []
        if t % 50 == 0 and not self.pc.drive.finished:
            view = old.snapshot(self.esp, t+550, 2)
            if not self.log["views"] or view["phase"] != self.log["views"][-1][1]["phase"]:
                self.log["views"].append([elapsed, view])
            source = self.pc.pending
            frame = self.receive(view)
            self.transmit(frame, source)
            if self.pc.drive.finished:
                outgoing.extend(self.esp(t+550, "!2"))
        elif t % 50 == 0 and "after_close" not in self.log:
            observer = old.snapshot(self.esp, t+550, 1)
            if not observer["owner"]:
                self.log["after_close"] = [elapsed, observer]
        for reply in self.replies:
            outgoing.extend(self.esp(t+550, reply))
        outgoing.extend(self.esp(t+550))

        # Ideal encoder steps from the applied goal, with fractional counts retained.
        steps = []
        for i, cps in enumerate(self.applied_pair()):
            self.fraction[i] += cps*5
            count = int(self.fraction[i]/1000)
            self.fraction[i] -= count*1000
            self.encoder[i] += count
            steps.append(-count if i else count)
        self.replies = self.stm(t, ("#" if t % 100 == 0 else ".")+"%d,%d" % tuple(steps))
        for line in self.queued:
            self.replies += self.stm(t, "$" if line == old.STOP else line)
        self.queued = [m for m in outgoing if m != "\x18"]
        for line in self.queued:
            if line.startswith(("BEGIN,", "SET,", "END,")):
                self.log["uart"].append([elapsed, line])
            if line.startswith("SET,"):
                _, ids, _, left, right, _ = decode_set((line+"\n").encode())
                self.targets[ids[4]] = (left, right)
        for line in self.replies:
            if line.startswith("FEEDBACK,"):
                self.log["feedback"].append([elapsed, line])
                self.applied = int(line.split(",")[11], 16)
        pwm = tuple(map(int, self.stm.status[2:4]))
        if pwm != self.pwm or not self.log["pwm"]:
            self.log["pwm"].append([elapsed, *pwm])
        if self.stm.status[4] != "-" and "stm_stop" not in self.log:
            self.log["stm_stop"] = [elapsed, self.stm.status[4]]
        self.pwm = pwm
        self.tick += 5

    def poll(self):
        if self.start_ns is None:
            return
        until = (self.clock()-self.start_ns)//MS
        while self.tick-FIRST <= until:
            self.step()
        if self.pc.cause and self.gate.state == "active":
            self.abort_requested = True

    def result(self, status, code):
        self.outcome = "succeeded" if (status, code) == (4, 0) else "failed"
        self.log["result"] = [self.clock(), status, code]

    def command(self, values, reason):
        now = self.clock()
        if reason != "forward":
            if self.goal is not None:
                self.log.setdefault("stop_ns", now)
            if self.pc.cause is None and self.goal is not None:
                cause = self.outcome if reason == "result" else reason
                frame = self.pc.stop(self.goal, cause)
                # Latch first. Never timestamp RELEASE before the action callback
                # if the 5 ms timer is behind the current simulation clock.
                while (self.tick-FIRST)*MS < now-self.start_ns:
                    self.step()
                self.transmit(frame)
            return ZERO
        self.poll()
        if self.pc.cause or self.gate.state != "active":
            return ZERO
        self.pc.offer(self.goal, FIRST*MS + now-self.start_ns, values)
        left, right = self.applied_pair() if any(values) else (0, 0)
        self.log["published"].append([now, self.applied, left, right])
        return ((left+right)*MM_PER_COUNT/2000, 0., 0., 0., 0., (right-left)*MM_PER_COUNT/233)

    def save(self):
        self.log.update(cause=self.pc.cause, returned=self.pc.returned, abort=self.pc.abort_reason,
                        observed_ms=self.tick-FIRST-5)
        self.path.write_text(json.dumps(self.log, allow_nan=False, separators=(",", ":"))+"\n")


@pytest.mark.skipif(not os.getenv("TMR_GZ_SESSION_DIR"), reason="opt-in isolated Gazebo run")
def test_room02(boards, monkeypatch):
    # The firmware fixture and the archived Gazebo launcher each use a different prepare.py.
    monkeypatch.delitem(sys.modules, "prepare", raising=False)
    case = os.environ["TMR_GZ_SESSION_CASE"]
    # The historical distance fault remains available in the offline audit.
    assert case in ("arrive", "cancel", "progress", "travel")
    out = Path(os.environ["TMR_GZ_SESSION_DIR"]).resolve()/case
    host = NativeSession(boards)
    goal60.launch(out, 30, 500 if case == "progress" else 200,
                  session=host, cancel=case == "cancel", station_cm=15 if case == "arrive" else 60,
                  force_abort=case == "progress")
    assert host.pc.cause == {"arrive":"succeeded", "cancel":"cancel", "progress":"failed",
                             "travel":"succeeded"}[case]
    assert host.pc.returned and host.pwm == (0, 0)
    assert host.log["after_close"][1]["owner"] == 0
    assert host.log["result"][1:] == {"arrive":[4, 0], "progress":[6, 105],
                                      "cancel":[5, 0], "travel":[4, 0]}[case]
    assert host.log["stm_stop"][1] == "dv_end"
    if case == "travel":
        left, right = map(int, host.log["views"][-1][1]["counts"])
        assert min(left, right) > 2100


def test_pause_keeps_one_session_and_cancel_latches(boards):
    from types import SimpleNamespace

    host = NativeSession(boards)
    host.gate = SimpleNamespace(state="active")
    host.clock = lambda: (ms + 1000)*MS
    ms = 0
    host.start("one")
    move = (.04, *ZERO[1:])
    for ms in range(0, 4400, 5):
        host.poll()
        if ms < 3150 and ms % 50 == 10:
            host.command(ZERO if 1200 <= ms < 2100 else move, "forward")
        if ms == 3150:
            host.gate.state = "closed"
            host.command(ZERO, "cancel")
            host.result(5, 0)
            host.command(ZERO, "result")
        if ms in (1100, 3000):
            assert min(host.pwm) > 0
        if 1300 < ms < 2100:
            assert host.pwm == (0, 0) and not host.pc.cause
        if ms > 3150:
            assert host.command(move, "blocked") == ZERO
    frames = host.log["ws"]
    assert frames[0][1].startswith("BV,DV1_RUN,")
    assert frames[-1][1].startswith("BV,RELEASE,") and frames[-1][0] == 3155  # next host tick
    assert all(t < 3150 and w.startswith("BV,DV1_SET,") for t, w, *_ in frames[1:-1])
    assert any(",STOPPED,NONE," in line for _, line in host.log["feedback"])
    assert host.pc.cause == "cancel" and host.pc.returned
    assert host.log["after_close"][1]["owner"] == 0
    assert host.pwm == (0, 0) and not host.abort_requested
