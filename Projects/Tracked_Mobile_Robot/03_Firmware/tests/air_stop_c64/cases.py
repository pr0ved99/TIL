"""C-64 PC-only stop and telemetry checks on both real state machines."""
import csv
import json
from pathlib import Path
import re
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "air_drive_c48")]
from air_coast_c62.cases import coast, boards, bridge, driver, gate, old
from test_c48 import end_fields, exercise, c25, offline_page, select

C63 = HERE.parents[2] / "assets/logs/pcb_design/2026-12-22_first_board/air_right_c63"


def trace(side):
    # The two late edges are assumed, not observed at exactly these times.
    plus, minus = ("o", "q") if side == "R" else ("m", "r")
    return [(31, plus), (41, plus), (51, plus),
            (55, minus), (65, minus), (95, minus), (155, minus)]


@pytest.mark.parametrize("side", ["R", "L"])
def test_bounded_settling(boards, side):
    log, result, steps = coast(boards, trace(side), side)
    assert log["back"] == "55" and int(log["bprev"]) - int(log["count"]) == 4
    assert log["reason"] == "done" and log["cps"] == "0"
    assert int(log["end"]) - int(log["off"]) >= 555
    assert any(s.startswith("REST,AS1,") for s in steps)
    assert result["phase"] == "LINK_OK" and result["proof47"]["stage"] == 3


def test_c63_observed_counts_and_window(boards):
    """One possible interpolation. The real snapshots do not include every 5 ms edge."""
    stm, esp = boards
    with (C63 / "timeline.csv").open() as f:
        rows = list(csv.DictReader(f))
    observed = {int(r["from_off_ms"]): int(r["right_count"]) for r in rows
                if r["right_count"] and -4 <= int(r["from_off_ms"]) <= 197}
    assert observed == {-4: 2290, 55: 2299, 65: 2298, 97: 2297, 165: 2296, 197: 2296}
    # Start at t=830 in the existing delayed-ARM host fixture. Model the
    # speed window endings at -130, -30, +70, +170 ms relative to PWM off.
    off = 5830
    edges = [(-8, "o"), (-4, "o")] + [(i, "o") for i in range(5, 45, 5)]
    edges += [(55, "q"), (65, "q"), (95, "q"), (155, "q")]
    speeds, positions = {}, {}

    def sample(t, op="."):
        reply = []
        dt = t - off
        while edges and edges[0][0] <= dt:
            delay, edge = edges.pop(0)
            reply += stm(off + delay, edge)
            if delay > 0:
                assert stm.status[:4] == ["6", "1", "0", "0"]
        if -5000 < dt <= 0 and op in (".", "#"):
            if dt <= -130:
                tick = (dt + 5000) // 10
                step = 2233*tick//487 - 2233*(tick-1)//487
            elif dt <= -30:
                step = 4 + int(dt % 20 == 0)
            else:
                step = 2 if dt == 0 else 5
            op += f"H:{step}"
        reply += stm(t, op)
        sample.status = stm.status
        for line in reply:
            if line.startswith("TEL,") and dt >= -30:
                tel = dict(s.split("=") for s in line.split(",")[1:])
                speeds[dt] = int(tel["right_cps"])
                positions[dt] = int(tel["right_count"])
        return reply

    sample.status = stm.status
    result, active, steps, status = exercise((sample, esp), "R", arm_boundary=(400, "="))
    log = end_fields(stm)
    assert len(active) == 500 and int(log["off"]) == off and not edges
    assert (log["bprev"], log["back"], log["bcps"]) == ("2300", "55", "450")
    assert [positions[n] for n in (-30, 70, 170, 270)] == [2278, 2298, 2296, 2296]
    assert [speeds[n] for n in (-30, 70, 170, 270)] == [450, 200, -20, 0]
    assert log["count"] == "2296" and log["reason"] == "done"
    assert int(log["end"]) - off >= 660
    assert steps.count(old.STOP) == 1 and status[1:4] == ["0", "0", "0"]
    assert result["phase"] == "LINK_OK" and result["proof47"]["stage"] == 3
    print("C-63 interpolation only", log, result["proof47"])


@pytest.mark.parametrize("edges,why", [
    ([(3, "q")], "reverse"), ([(53, "-")], "reverse"), ([(53, "<")], "reverse"),
    ([(53, "q"), (63, "o")], "reverse"), ([(101, "q")], "reverse"),
    ([(53, "q"), (201, "q")], "reverse"), (trace("R") + [(175, "q")], "reverse"),
    ([(55, "q"), (65, "<")], "reverse"), ([(53, "r")], "idle_moved"),
    ([(53, "q"), (63, "m")], "idle_moved"), ([(53, "q"), (63, "!")], "estop"),
    ([(53, "q"), (63, "p")], "output"), ([(53, "q"), (63, "n")], "encoder"),
])
def test_interrupt_immediately(boards, edges, why):
    log, result, _ = coast(boards, edges)
    assert log["reason"] == why and int(log["end"]) - int(log["off"]) == edges[-1][0]
    assert result["phase"] != "LINK_OK"


@pytest.mark.parametrize("fault", ["after_rest", "lost_rest", "stop_ack", "stop_tel"])
def test_proof_still_required(boards, fault):
    log, result, _ = coast(boards, trace("L"), "L", fault)
    if fault.startswith("stop"):
        assert result["phase"] == "LINK_UNCONFIRMED" and result["proof47"]["stage"] < 3
    else:
        assert result["phase"] == "LINK_ABORTED" and log["reason"] != "done"


@pytest.mark.parametrize("delays", [(100, 200), (30, 45, 60, 75), (45,), (55, 65)])
def test_allowed_edges_are_still_motion(boards, delays):
    log, result, _ = coast(boards, [(dt, "q") for dt in delays])
    assert log["reason"] == "done" and result["phase"] == "LINK_OK"
    assert int(log["end"]) - int(log["off"]) >= delays[-1] + 400


@pytest.mark.parametrize("tick,field,value", [
    (1400, "right_cps", -10), (5900, "right_cps", -41), (5900, "right_pwm", 90),
    (5900, "right_count", 1995), (5900, "left_count", 1), (5900, "left_cps", 10),
    (5900, "encoder_arm_seq", 444), (5900, "encoder_valid", 0),
])
def test_esp_rejects_inconsistent_telemetry(boards, tick, field, value):
    stm, esp = boards
    injected = []

    def receive(t, op="."):
        if op.startswith(f"TEL,t_ms={tick},"):
            altered = re.sub(fr"\b{field}=-?\d+", f"{field}={value}", op)
            assert altered != op
            injected.append(t)
            op = altered
        reply = esp(t, op)
        receive.status = esp.status
        return reply

    receive.status = esp.status
    result, active, steps, status = exercise((stm, receive), "R")
    assert len(injected) == 1 and active and result["phase"] != "LINK_OK"
    assert status[2:4] == ["0", "0"] and steps.count(old.STOP) == 1


def test_right_stop_in_offline_browser(boards, bridge, tmp_path):
    """Send a real W key event only to a mock WebSocket on a local HTML copy."""
    stm, esp = boards
    edges = trace("R")
    seen = []

    def sample(t, op="."):
        off = int(stm.status[6])
        reply = []
        while off and edges and off + edges[0][0] <= t:
            dt, event = edges.pop(0)
            reply += stm(off + dt, event)
            assert stm.status[2:4] == ["0", "0"]
        reply += stm(t, op)
        sample.status = stm.status
        return reply

    sample.status = stm.status
    with c25.Chrome(tmp_path) as c:
        c.page(offline_page(bridge))
        js = c.evaluate
        assert js("peer.onopen();sent.pop()") == "HELLO"
        view = old.snapshot(esp, 861)
        js(f"feed({json.dumps(view)});air.click();side.value='R';side.onchange();arm.click()")
        c.call("Input.dispatchKeyEvent", type="keyDown", code="KeyW", key="w")
        request = js("sent.pop()")
        assert request == select("R", ticket=view["k44"])

        def browser(t, data):
            if "rc" in data:
                seen.append(data["rc"])
            return js(f"clock={t};feed({json.dumps(data)});sent.pop()||null")

        result, active, steps, _ = exercise((sample, esp), "R", browser=(browser, request))
        assert not edges and min(seen) < 0 and len(active) == 500
        assert result["phase"] == "LINK_OK" and result["proof47"]["stage"] == 3
        assert steps.count(old.STOP) == 1 and js("result.textContent") == "완료 · 정지 확인"
