"""Compare control outputs using the actual saved C-48/C-67 state machines, on PC only."""
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "air_drive_c48")]
from test_c48 import driver, bridge, gate, c25, FLAG, exercise, session, old

FIELDS = "sent received event first last current k1 enc gyro delay gap errors closed".split()


@pytest.fixture(scope="module")
def model(driver):
    """The stock PC fixture yields a private temporary source tree."""
    core = c25.CORE
    root = driver.parent
    source = (HERE.parent / "air_drive_c48/stm.c").read_text()
    assert source.count("#undef main") == 1
    source = source.replace("#undef main", '#undef main\n#include "drain.inc"')
    a = source.index("        if (*op == '?')")
    b = source.index("        if (*op == '!')", a)
    source = source[:a] + r"""
        if (*op == '?') {
            op[strcspn(op, "\r\n")] = 0;
            finish(op+1);
            continue;
        }
        advance_usb();
""" + source[b:]
    (root / "post.c").write_text(source)
    exe = root / "post"
    subprocess.run(["cc", FLAG, "-std=c11", "-Wall", "-Werror", "-O1", "-fsanitize=undefined",
                    "-fno-sanitize-recover=all", "-I", root, "-I", HERE, "-I", HERE.parent,
                    "-I", HERE.parent/"k1_voltage_c24", "-I", core/"Src",
                    root/"post.c", core/"Src/k1_voltage.c", "-o", exe], check=True, timeout=25)
    return exe


def run(exe, bridge, side, fault="", mode=""):
    with session(exe, bridge) as (stm, esp):
        trace = []

        def record(t, op="."):
            reply = stm(t, op)
            record.status = stm.status
            trace.append((t, op, reply, stm.status))
            return reply

        result, pwm, steps, status = exercise((record, esp), side, fault)
        assert status[1:4] == ["0", "0", "0"] and steps.count(old.STOP) == 1
        log, *rest = stm(9000, "?" + mode)
        assert log.startswith("AIR48,") and f"reason={status[4]}," in log
        stats = {}
        if mode:
            stats_line, = rest
            tag, *values = stats_line.split()
            assert tag == "STATS"
            stats = dict(zip(FIELDS, map(int, values), strict=True))
            print("C87", side, fault or "none", mode, status[4], result["phase"], *values)
        return (result, pwm, steps, status, trace, log), stats


@pytest.mark.parametrize("side", ("L", "R"))
def test_no_change(driver, model, bridge, side):
    baseline, _ = run(driver, bridge, side)
    idle, before = run(model, bridge, side, mode="off")
    enabled, after = run(model, bridge, side, mode="normal")
    assert baseline == idle == enabled
    assert baseline[0]["phase"] == "LINK_OK" and len(baseline[1]) == 500
    assert before["sent"] == before["received"] == 0
    assert after["sent"] == after["received"] == 120
    assert before["event"] == after["event"] < after["first"]
    assert after["last"] - after["first"] >= 11900
    for k in ("current", "k1", "enc", "gyro"):
        assert before[k] == after[k] and after[k] > 140
    assert not after["errors"]


@pytest.mark.parametrize("fault", ["!", "r", "u", "v", "d", "g", "stall", "poll",
                                   "expire", "release", "stop_ack", "stop_tel"])
def test_preserve_fault(driver, model, bridge, fault):
    baseline, _ = run(driver, bridge, "L", fault)
    simulated, stats = run(model, bridge, "L", fault, "normal")
    assert baseline == simulated and baseline[0]["phase"] != "LINK_OK"
    if fault in ("stop_ack", "stop_tel"):
        # STM32 cannot infer receipt by ESP32. Even a complete diagnostic
        # must not fill the missing stop proof or change the browser verdict.
        assert simulated[3][4] == "done" and simulated[0]["phase"] == "LINK_UNCONFIRMED"
        assert simulated[0]["proof47"]["stage"] < 3 and stats["received"] == 120
    else:
        assert stats["sent"] == stats["received"] == 0


@pytest.mark.parametrize("mode", ["lag", "refuse", "cut", "rise", "release", "reboot", "high", "outage"])
def test_transfer_pressure(driver, model, bridge, mode):
    baseline, _ = run(driver, bridge, "R")
    simulated, stats = run(model, bridge, "R", mode=mode)
    assert simulated == baseline
    if mode == "lag":
        assert stats["received"] == 120 and stats["last"]-stats["first"] >= 12700
        assert not stats["errors"]
    elif mode == "high":
        assert stats["sent"] == 0
    else:
        assert 0 < stats["received"] <= stats["sent"] < 120
        if mode != "cut":
            assert stats["closed"]
        if mode in ("refuse", "outage"):
            assert stats["errors"] > 0


def test_serial_outage(model, bridge):
    baseline, before = run(model, bridge, "R", mode="outage_off")
    enabled, after = run(model, bridge, "R", mode="outage")
    assert baseline == enabled
    assert before["sent"] == 0 and after["closed"] and before["errors"] > 0
    for k in ("current", "k1", "enc", "gyro", "delay", "gap", "errors", "event"):
        assert before[k] == after[k], k


def test_near_boundary(model, bridge):
    baseline, idle = run(model, bridge, "R", mode="off")
    unchecked, late = run(model, bridge, "R", mode="unguarded")
    enabled, guarded = run(model, bridge, "R", mode="edge")
    assert baseline == unchecked == enabled
    assert guarded["first"] > late["first"] and late["first"] % 100 == 99
    assert guarded["received"] == late["received"] == 120
    assert late["delay"] > idle["delay"]
    assert guarded["gap"] <= idle["gap"] and guarded["delay"] <= idle["delay"]
