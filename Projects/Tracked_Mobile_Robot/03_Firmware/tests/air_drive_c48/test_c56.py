"""C-56: hold both encoder counts still, then change only the idle side.

The elapsed time is relative to the mock PWM write. This tests the firmware's
decision, not the physical origin of the encoder edge.
"""
import pytest

from test_c48 import boards, bridge, driver, end_fields, exercise, gate, old


@pytest.mark.parametrize("edge,reason,elapsed", [
    ("q", "idle_moved", 35),  # observed right -1
    ("o", "idle_moved", 35),  # opposite polarity
    (None, "no_start", 500),  # both encoders remain still
])
def test_c56_left_start(boards, edge, reason, elapsed):
    stm, esp = boards
    start = None
    injected = False

    def sample(t, op="."):
        nonlocal start, injected
        feedback = stm(t, op)
        if start is None and stm.status[2:4] == ["90", "0"]:
            start = int(stm.status[5])
            assert t == start
            feedback += stm(t, "f")  # suppress the fixture's synthetic travel
        if edge and start is not None and t == start + 30 and op in (".", "#"):
            assert not injected and stm.status[2:4] == ["90", "0"]
            feedback += stm(start + 35, edge)
            assert stm.status[2:5] == ["0", "0", "idle_moved"]
            injected = True
        sample.status = stm.status
        return feedback

    sample.status = stm.status
    result, on, steps, status = exercise((sample, esp))
    assert on and injected == bool(edge)
    assert status[1:5] == ["0", "0", "0", reason]
    assert result["phase"] == "LINK_ABORTED" and steps.count(old.STOP) == 1
    assert result["proof47"]["stage"] == 3
    log = end_fields(stm)
    assert log["phase"] == "5" and log["reason"] == reason
    assert int(log["on"]) == start and int(log["off"]) == start + elapsed
    assert log["off"] == log["end"]
