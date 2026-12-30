"""DV1 time limit during an incoming SET. Host UART and encoders only."""
import pytest

from test_drive_runtime import exercise
from test_track183 import boards, bridge, driver, gate, profile  # noqa: F401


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
