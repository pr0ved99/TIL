"""Host DV1 with simulated CCR/encoders. Keep running after the first stop."""
import json

import pytest

from test_drive_runtime import Drive, exercise
from test_track183 import boards, bridge, driver, gate, old, profile  # noqa: F401
from ros2_turn import PLAN, TURN, ZERO


# Input cut, STM32 terminal reason, ESP32 phase and reason seen by the observer.
CASES = [
    ("release", "RELEASE", "LINK_OK", "RELEASE"),
    ("silence", "TARGET_EXPIRED", "LINK_ABORTED", "TARGET_EXPIRED"),
    ("socket", "FAULT", "LINK_UNCONFIRMED", "owner_closed"),
    ("transport", "FAULT", "LINK_UNCONFIRMED", "transport_lost"),
    ("uart", "TARGET_EXPIRED", "LINK_UNCONFIRMED", "end_timeout"),
]


@pytest.mark.parametrize("cut", [600, 1250], ids=["before-launch", "moving"])
@pytest.mark.parametrize("cause,reason,phase,detail", CASES, ids=[c[0] for c in CASES])
def test_old_motion_is_not_rearmed(boards, cut, cause, reason, phase, detail):
    stm, esp = boards
    esp(869, "^")  # ROS socket 2
    pc = Drive(PLAN)
    pending, replies = [], []
    frames, feedback, motion = [], [], []
    last_set = off = None
    for t in range(320, 3500, 5):
        now, ns = t + 550, t * 1_000_000
        outgoing = []
        broken = cause == "uart" and cut <= t <= 1800
        if t == cut and cause in ("socket", "transport"):
            outgoing += esp(now, "!2" if cause == "socket" else "$")
        if t == 2050:
            if cause != "socket":
                outgoing += esp(now, "!2")
            esp(now, "^+")  # New WebSocket, same boot pair and slot

        if t == 320 or t % 50 == 0:
            observer = 1 if cause == "socket" and cut <= t < 2050 else 2
            view = old.snapshot(esp, now, observer)
            wire = None
            if t < cut:
                wire = pc.update(view, (ns, ZERO if not pc.q else TURN), ns)
                if wire and wire.startswith("BV,DV1_SET,"):
                    last_set = wire
            elif t == cut and cause == "release":
                wire = pc.release()
                assert wire.startswith("BV,RELEASE,")
            elif cause == "release" and t < 2050:
                assert pc.update(view, (ns, TURN), ns) is None
            if wire:
                ack, = esp(now, "~2" + wire)
                assert json.loads(ack)["accepted"]
                assert pc.update(json.loads(ack), None, ns) is None
            if t == 2000:
                assert (view["phase"], view["reason"]) == (phase, detail)
                if cause == "release":
                    assert pc.finished and pc.release() is None
                if phase != "LINK_UNCONFIRMED":
                    assert view["state"] == "STOPPED"
                    assert view["still"][1] - view["still"][0] == 100
            if t == 2150:
                assert view["session"] == 3 and ",s=2," in last_set
                ack, = esp(now, "~2" + last_set)
                assert json.loads(ack)["accepted"] is False

        for line in replies:
            if not broken:
                outgoing += esp(now, line)
        outgoing += esp(now)
        if t >= cut:
            assert not any(s.startswith(("BEGIN,", "SET,")) for s in outgoing)

        left, right = map(int, stm.status[2:4])
        step = int(left > 0), 2 * int(right < 0)
        replies = stm(t, ("#" if t % 100 == 0 else ".") + "%d,%d" % step)
        if t == 2400:
            pending.append(next(m for m in frames if m.startswith("BEGIN,")))
        if t == 2450:
            pending.append(next(m for m in reversed(frames) if m.startswith("SET,")))
        for line in pending:
            replies += stm(t, "$" if line == old.STOP else line)
        feedback.extend(s for s in replies if s.startswith("FEEDBACK,"))
        if broken:
            pending = []
        else:
            pending = [m for m in outgoing if m != "\x18" and not m.startswith("WS ")]
        frames.extend(pending)

        if t >= cut and not int(stm.status[1]) and off is None:
            off = t
        if off is not None:
            assert stm.status[1:4] == ["0", "0", "0"]
        if any(map(int, stm.status[2:4])):
            motion.append(t)
    assert off is not None and cut <= off <= cut + 200
    assert motion == list(range(900, off, 5))
    assert sum(s.startswith("BEGIN,") for s in frames) == 1
    terminal = [tuple(s.split(",")[-3:-1]) for s in feedback if s.split(",")[-2] != "NONE"]
    assert terminal == [("OUTPUT_OFF", reason), ("STOPPED", reason)]


TURN06 = ((32, 26), (16, 23), (0, 6))
TURN07 = ((24, 17), (7, 11), (0, 3))


@pytest.mark.parametrize(
    "steps,release,off,reason,detail",
    [(TURN06, 1150, 1155, "RELEASE", "dv_end"),
     (TURN06, 1200, 1200, "FAULT", "feedback"),
     (TURN06[:2] + ((1, 6),), 1200, 1205, "RELEASE", "dv_end"),
     (TURN07, 1150, 1155, "RELEASE", "dv_end"),
     (TURN07, 1550, 1200, "FAULT", "feedback")],
)
def test_first_pi_window(boards, steps, release, off, reason, detail):
    """Replay 100 ms encoder deltas with a simulated command schedule."""
    stm, esp = boards
    windows = dict(zip((1000, 1100, 1200), steps, strict=True))

    def sample(t, op):
        if op.startswith((".", "#")) and t <= 1200:
            # The simulator subtracts the right step. PWM first turns on at 900.
            op = op[0] + "%d,%d" % windows.get(t, (0, 0))
        rows = stm(t, op)
        sample.status = stm.status
        return rows

    sample.status = stm.status
    trace, sent, views, replies, _ = exercise(
        (sample, esp), who=2, seconds=2, release=release,
        period=50, command=lambda _: (500, -500),
    )
    assert [t for t, l, r in trace if l or r] == list(range(900, off, 5))
    ends = [m for m in sent if m.startswith("END,DV1,")]
    if release > off:
        # Turn 07: the controller had already stopped before button-up.
        assert not ends
    else:
        end, = ends
        assert ",RELEASE," in end
    assert (views[-1]["phase"], views[-1]["reason"]) == (
        "LINK_OK" if reason == "RELEASE" else "LINK_ABORTED", reason)
    for row, state in zip(replies[-2:], ("OUTPUT_OFF", "STOPPED"), strict=True):
        assert f",{state},{reason}," in row
        if ends:
            assert (row.split(",")[6] == ends[0].split(",")[6]) == (reason == "RELEASE")
    assert stm.status[4] == detail
    if detail == "feedback":
        log, = stm(2000, "?")
        left, right = map(sum, zip(*steps))
        assert "reason=feedback,changes=0" in log
        assert log.endswith(f",dl={left},dr={-right}")
