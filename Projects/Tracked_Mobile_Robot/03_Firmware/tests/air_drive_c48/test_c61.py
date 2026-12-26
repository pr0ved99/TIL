"""C-61: inject a synthetic right encoder edge 53 ms after PWM stops.

The USB counter samples straddle the event too coarsely to recover the
exact triggering step. Keep this hypothesis distinct from the raw log.
"""
import pytest

from test_c48 import boards, bridge, build_driver, end_fields, exercise, gate, old
from air_coast_c62.check import BASE, FILES, copy_core, source


@pytest.fixture(scope="module")
def driver(tmp_path_factory):
    """Keep this historical reproduction on the two files used during C-61."""
    core = copy_core(tmp_path_factory.mktemp("c61"), {p: source(p, BASE) for p in FILES})
    yield from build_driver(core)


@pytest.mark.parametrize("edge", [None, "o", "q"], ids=["still", "plus_one", "minus_one"])
def test_right_coast(boards, edge):
    stm, esp = boards
    injected = False

    def sample(t, op="."):
        nonlocal injected
        reply = stm(t, op)
        off = int(stm.status[6])
        if not injected and off and t == off + 50 and op in (".", "#"):
            assert stm.status[:4] == ["6", "1", "0", "0"]
            reply += stm(off + 53, edge or ".")
            injected = True
        sample.status = stm.status
        return reply

    result, active, commands, status = exercise((sample, esp), "R")
    log = end_fields(stm)
    assert injected and len(active) == 500 and int(log["off"]) - int(log["on"]) == 5000
    assert commands.count(old.STOP) == 1 and result["proof47"]["stage"] == 3
    assert status[1:4] == ["0", "0", "0"]
    if edge == "q":
        assert log["reason"] == "reverse" and log["phase"] == "6"
        assert int(log["end"]) - int(log["off"]) == 53
        assert result["phase"] == "LINK_ABORTED" and result["reason"] == "new_offer"
    else:
        assert log["reason"] == "done" and result["phase"] == "LINK_OK"
