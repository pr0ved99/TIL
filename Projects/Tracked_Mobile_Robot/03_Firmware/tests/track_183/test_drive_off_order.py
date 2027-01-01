"""DV1 time limit during an incoming SET. Host UART and encoders only."""
import json

import pytest

from test_drive_runtime import Drive, exercise
from test_track183 import boards, bridge, driver, gate, old, profile  # noqa: F401
from ros2_turn import PLAN, TURN, ZERO


class SplitSet:
    """The last update crosses the 2900 ms deadline (900 ms launch + 2 s)."""

    def __init__(self, stm, prefix):
        self.stm = stm
        self.prefix = prefix
        self.update = None
        self.order = []

    @property
    def status(self):
        return self.stm.status

    def __call__(self, t, op):
        # Same valid SET and CRC. Keep the incomplete line through the cutoff.
        if t == 2855 and op.startswith("SET,"):
            assert self.update is None
            self.update = op
            return []
        rows = []
        if t == 2900 and op.startswith("#"):
            assert self.update and self.update[self.prefix].isupper()
            assert not self.stm(2899, ":[" + self.update[:self.prefix])
        elif t == 2905 and op.startswith("."):
            rows += self.stm(2904, ":" + self.update[self.prefix:])
        elif t == 2910 and op.startswith("."):
            rows += self.stm(t, "%")  # complete the held TEL
        rows += self.stm(t, op)
        for row in rows:
            if ",OUTPUT_OFF,TIME_LIMIT," in row:
                self.order.append("off")
            if row.startswith("TEL,t_ms=2900,state=DISARMED,"):
                assert ",left_pwm=0,right_pwm=0," in row
                self.order.append("tel")
        return rows


@pytest.mark.parametrize("owner", [1, 2], ids=["browser", "ros2"])
@pytest.mark.parametrize("prefix", [1, 4, 8])
def test_terminal_feedback_before_disarmed_tel(boards, owner, prefix):
    stm, esp = boards
    edge = SplitSet(stm, prefix)
    trace, _, states, replies, _ = exercise(
        (edge, esp), who=owner, command=lambda _: (500, -500),
        seconds=2, period=50, release=5000,
    )
    assert [t for t, l, r in trace if l or r] == list(range(900, 2900, 5))
    assert edge.order == ["off", "tel"]
    assert sum(",STOPPED,TIME_LIMIT," in r for r in replies) == 1
    assert (states[-1]["phase"], states[-1]["reason"]) == ("LINK_OK", "TIME_LIMIT")
    assert states[-1]["still"][1] - states[-1]["still"][0] == 100
    assert stm.status[2:4] == ["0", "0"]


@pytest.mark.parametrize("reject_first", [False, True], ids=["turn04", "turn10"])
def test_ros_set_rejected_after_time_limit(boards, reject_first):
    """Deliver the actual ESP rejection on either side of the periodic snapshot."""
    stm, esp = boards
    esp(869, "^")
    pc = Drive(PLAN, observe_rejected_stop=True)
    pending, replies, delayed = [], [], None
    for t in range(320, 4100, 5):
        now = t + 550
        outgoing = []
        if t == 320 or t % 50 == 0:
            view = old.snapshot(esp, now, 2)
            ns = t * 1_000_000
            if (reject_first and delayed and not pc.closing
                    and view["phase"] == "LINK_STOP"):
                ack, = esp(now, "~2" + delayed)
                assert json.loads(ack)["accepted"] is False
                release = pc.update(json.loads(ack), None, ns)
                assert release.startswith("BV,RELEASE,")
                assert pc.rejected_set == pc.last_ack + 1 == pc.q - 1
                cleanup, = esp(now, "~2" + release)
                assert json.loads(cleanup)["accepted"] is False
                assert pc.update(json.loads(cleanup), None, ns) is None
                assert pc.closing and not pc.finished and pc.release() is None
            cmd = pc.update(view, (ns, ZERO if not pc.q else TURN), ns)
            if cmd:
                assert delayed is None
                if t == 2900:
                    # Keep the last command in flight across STM32 output-off.
                    assert cmd.startswith("BV,DV1_SET,")
                    delayed = cmd
                else:
                    ack, = esp(now, "~2" + cmd)
                    assert pc.update(json.loads(ack), None, ns) is None
            if delayed and pc.closing and pc.rejected_set is None:
                assert (view["phase"], view["state"]) == ("LINK_STOP", "OUTPUT_OFF")
                ack, = esp(now, "~2" + delayed)
                assert json.loads(ack)["accepted"] is False
                assert pc.update(json.loads(ack), None, ns) is None
                assert pc.rejected_set == pc.last_ack + 1 == pc.q and not pc.finished
            if pc.finished:
                assert pc.rejected_set and pc.release() is None
                assert (pc.rejected_release is not None) == reject_first
                assert (view["phase"], view["state"], view["reason"]) == (
                    "LINK_OK", "STOPPED", "TIME_LIMIT")
                assert view["still"][1] - view["still"][0] == 100
                return
        for line in replies:
            outgoing += esp(now, line)
        outgoing += esp(now)
        if pc.closing:
            assert not any(line.startswith(("BEGIN,", "SET,", "END,")) for line in outgoing)
        left, right = map(int, stm.status[2:4])
        step = (int(left > 0), 2 * int(right < 0))
        replies = stm(t, ("#" if t % 100 == 0 else ".") + "%d,%d" % step)
        for line in pending:
            replies += stm(t, line)
        pending = outgoing
        if t >= 2900:
            assert stm.status[2:4] == ["0", "0"]
    pytest.fail(str(view))
