"""PC only. Drive real STM32 and ESP32 state machines through their host fixtures."""
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "air_drive_c48"))
from test_c48 import boards, bridge, driver, end_fields, exercise, gate, old


def coast(boards, edges, side="R", fault=""):
    stm, esp = boards
    remaining = list(edges)
    executed = []

    def sample(t, op="."):
        # Deliver sub-tick changes before the next poll. Never rewind time when
        # the host also sends a KEEP at the preceding timestamp.
        reply = []
        off = int(stm.status[6])
        while off and remaining and off + remaining[0][0] <= t:
            delay, action = remaining.pop(0)
            assert stm.status[:4] == ["6", "1", "0", "0"]
            reply += stm(off + delay, action)
            assert stm.status[2:4] == ["0", "0"]
            executed.append(delay)
        reply += stm(t, op)
        sample.status = stm.status
        return reply

    result, active, steps, status = exercise((sample, esp), side, fault)
    log = end_fields(stm)
    assert len(executed) == len(edges) and len(active) == 500
    assert int(log["off"]) - int(log["on"]) == 5000
    assert status[1:4] == ["0", "0", "0"] and steps.count(old.STOP) == 1
    return log, result, steps


@pytest.mark.parametrize("side,op", [("R", "q"), ("L", "r")])
def test_single_coast_edge(boards, side, op):
    forward = "o" if side == "R" else "m"
    log, result, steps = coast(boards, [(23, forward), (33, forward), (53, op)], side)
    assert log["back"] == "53" and int(log["bcps"]) >= 0
    assert int(log["bprev"]) - 1 == int(log["count"]) == int(log["prev"])
    assert log["valid"] == "1" and log["cps"] == "0"
    assert log["reason"] == "done" and result["phase"] == "LINK_OK"
    assert int(log["end"]) - int(log["off"]) >= 453
    assert any(x.startswith("REST,AS1,") for x in steps)
    assert result["proof47"]["stage"] == 3


@pytest.mark.parametrize("edges,why,back", [
    ([(3, "q")], "reverse", 0),
    ([(53, "-")], "reverse", 0),
    ([(53, "<")], "reverse", 0),
    ([(53, "q"), (63, "q")], "reverse", 53),
    ([(53, "q"), (63, "o"), (73, "q")], "reverse", 53),
    ([(53, "q"), (73, "<")], "reverse", 53),
    ([(101, "q")], "reverse", 0),
    ([(123, "q")], "reverse", 0),
    ([(53, "r")], "idle_moved", 0),
    ([(53, "q"), (63, "m")], "idle_moved", 53),
    ([(53, "q"), (63, "!")], "estop", 53),
])
def test_coast_rejects(boards, edges, why, back):
    log, result, _ = coast(boards, edges)
    assert log["phase"] == "6" and log["reason"] == why
    assert int(log["back"]) == back
    assert int(log["end"]) - int(log["off"]) == edges[-1][0]
    assert log["sample"] == log["end"]
    if edges[-1][1] == "<":
        assert log["cps"] == "-10"
    if edges[-1][1] in ("q", "-"):
        assert int(log["count"]) - int(log["prev"]) == (-2 if edges[-1][1] == "-" else -1)
    assert result["phase"] == "LINK_ABORTED" and result["proof47"]["stage"] == 3


@pytest.mark.parametrize("side,op", [("L", "r"), ("R", "q")])
def test_live_pwm_always_trips(boards, side, op):
    result, active, steps, status = exercise(boards, side, fault=op)
    log = end_fields(boards[0])
    assert active and len(active) < 500 and steps.count(old.STOP) == 1
    assert log["phase"] == "5" and log["reason"] == "reverse" and log["back"] == "0"
    assert log["end"] == log["off"] and int(log["prev"]) - int(log["count"]) == 1
    assert status[1:4] == ["0", "0", "0"] and result["phase"] == "LINK_ABORTED"


def test_no_second_chance_after_rest_offer(boards):
    log, result, _ = coast(boards, [(23, "m"), (53, "r")], "L", "after_rest")
    assert log["back"] == "53" and log["reason"] == "moved_after_rest"
    assert result["phase"] == "LINK_ABORTED"


def test_single_decrement_with_later_negative_speed_still_stops(boards):
    log, result, _ = coast(boards, [(53, "q")])
    assert log["back"] == "53" and log["cps"] == "-10"
    assert int(log["end"]) - int(log["off"]) == 110
    assert log["reason"] == "reverse" and log["count"] == log["prev"]
    assert result["phase"] == "LINK_ABORTED" and result["proof47"]["stage"] == 3


def test_last_millisecond(boards):
    log, result, _ = coast(boards, [(23, "o"), (100, "q")])
    assert log["back"] == "100" and log["reason"] == "done"
    assert result["phase"] == "LINK_OK" and result["proof47"]["stage"] == 3
