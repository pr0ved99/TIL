"""PC only. Compare the same left-hand count trajectory with and without a right edge."""
import json
from pathlib import Path
import sys

import pytest

from test_c48 import boards, bridge, driver, end_fields, exercise, gate, old

PROJECT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / "05_ROS2_Integration/bench/nav2_first_goal"))
try:
    from motor_bench import FIELDS, recover
finally:
    sys.path.pop(0)


def left_traces():
    files = PROJECT / "assets/logs/sensor_design"
    for run in (152, 155, 156):
        for path in sorted((files / f"2026-12-21_sensor_link_{run}").glob("motorbench-MXULF*.json")):
            log = json.loads(path.read_text())
            meta, data = recover(log)
            assert meta["side"] == 1 and not meta["pi"] and meta["signs"] == [1]
            states = [s for _, s in log["states"] if s["sel"] == log["sel"]]
            assert states[0]["index"] == 0
            start = next(s["edge"] for s in states if s["index"] == 1)
            left, right = map(int, states[0]["counts"])
            trace = []
            for sample in data:
                r = dict(zip(FIELDS, sample, strict=True))
                assert r["count_R"] == right and r["cps_R"] == r["pwm_R"] == 0
                trace.append((r["enc"] - start, r["count_L"] - left))
            yield log["session"], meta, trace


def test_historical_single_track():
    # The release aborts are valid motion observations, not completed trials.
    traces = list(left_traces())
    assert len(traces) == 6
    assert {s: (m["value"], m["terminal"], pts[0]) for s, m, pts in traces} == {
        3: (90, "PASS", (55, 6)), 31: (100, "PASS", (45, 5)),
        24: (110, "ABORTED", (45, 9)), 32: (110, "ABORTED", (40, 5)),
        33: (120, "ABORTED", (45, 8)), 34: (110, "PASS", (40, 6)),
    }


@pytest.mark.parametrize("boards", [None, "c51"], indirect=True, ids=["zero", "offset"])
@pytest.mark.parametrize("delay", [0, 35])
@pytest.mark.parametrize("right_edge", [False, True])
def test_left_90_trace(boards, delay, right_edge):
    """Resample session 3 (152) at 10 ms. The first 55 ms were unobserved."""
    meta, pts = next((m, points) for session, m, points in left_traces() if session == 3)
    assert meta["value"] == 90 and pts[:2] == [(55, 6), (155, 39)]
    assert pts[49:51] == [(4955, 1976), (5055, 2019)]

    def position(elapsed):
        if elapsed <= delay:
            return 0
        a, x = delay, 0
        for b, y in pts:
            if elapsed <= b:
                return x + (y - x) * (elapsed - a) // (b - a)
            a, x = b, y
        raise AssertionError("outside trace")

    stm, esp = boards
    start = None
    last = 0
    injected = False

    def sample(t, op="."):
        nonlocal start, last, injected
        feedback = []
        if start is not None and op in (".", "#") and stm.status[2] == "90":
            elapsed = t - start
            if right_edge and elapsed == 40:
                # Interpose the idle-side change between consecutive host polls.
                assert last == (0 if delay else 3)
                feedback += stm(start + 35, "q")
                assert stm.status[2:5] == ["0", "0", "idle_moved"]
                injected = True
            else:
                count = position(elapsed)
                op += f"H:{count-last}"
                last = count
        feedback += stm(t, op)
        if start is None and stm.status[2:4] == ["90", "0"]:
            start = int(stm.status[5])
            assert start == t
        sample.status = stm.status
        return feedback

    sample.status = stm.status
    result, on, steps, status = exercise((sample, esp), arm_boundary=(400, "%"))
    assert on and injected == right_edge and status[2:4] == ["0", "0"]
    assert result["proof47"]["stage"] == 3 and steps.count(old.STOP) == 1
    log = end_fields(stm)
    assert int(log["on"]) == start and log["sync"] == "1"
    if right_edge:
        assert result["phase"] == "LINK_ABORTED" and log["reason"] == "idle_moved"
        assert int(log["off"]) == start + 35 and log["phase"] == "5"
    else:
        assert result["phase"] == "LINK_OK" and log["reason"] == "done"
        assert len(on) == 500 and int(log["off"]) == start + 5000
        assert last == position(5000) == 1995
