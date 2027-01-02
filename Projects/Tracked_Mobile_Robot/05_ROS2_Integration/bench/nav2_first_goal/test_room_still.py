"""Offline coverage of the attended stationary acquisition window."""
from pathlib import Path
import gzip
import json
import pytest

from room_still import StillWindow

LOG = Path(__file__).resolve().parents[3] / "assets/logs/sensor_design"


def capture(rel):
    with gzip.open(LOG / ("2027-01-02_room02_" + rel)) as f:
        yield from map(json.loads, f)


@pytest.mark.parametrize("name", ["live", "cable"])
def test_previous_stationary(name):
    gate = StillWindow()
    for row in capture(name + "/status.ndjson.gz"):
        if gate.feed(row):
            assert 2_000_000_000 <= row["monotonic_ns"] - gate.since < 2_250_000_000
            return
    pytest.fail("no stable interval")


def test_interrupted_supply_never_invites_a_scan():
    gate = StillWindow()
    with pytest.raises(ValueError, match="J7 fell"):
        for row in capture("rviz/start/before.ndjson.gz"):
            assert not gate.feed(row)
    with pytest.raises(ValueError, match="already stopped"):
        gate.feed(row)


def observed():
    return list(capture("rviz/start/before.ndjson.gz"))[-7:]


def held():
    rows = observed()[:4]
    last = rows[-1]
    for i in range(1, 23):
        s = dict(last["status"], right_cps=0, k1=dict(last["status"]["k1"], state="J7_ONLY"))
        rows.append(dict(last, monotonic_ns=last["monotonic_ns"] + i * 100_000_000, status=s))
    return rows


def test_one_tick_at_634mv_needs_entire_stable_interval():
    gate = StillWindow()
    assert [gate.feed(row) for row in held()] == [False]*24 + [True, True]


@pytest.mark.parametrize("change", ["move", "speed", "gap", "voltage", "estop", "boot",
                                    "earlier", "reverse", "status", "output", "stale"])
def test_rejections_before_or_after_settling(change):
    rows = held()
    end, s = rows[-1], rows[-1]["status"]
    if change == "move":
        s["left_count"] = "1"
    elif change == "speed":
        s["left_cps"] = 10
    elif change == "gap":
        end["monotonic_ns"] += 150_000_000
    elif change == "voltage":
        s["k1"]["j8_uv"] = 300_000
    elif change == "estop":
        s["reason"] = "DISARMED"
    elif change == "boot":
        s["boot_id"] += 1
    elif change == "earlier":
        rows[0]["status"]["left_cps"] = -10
    elif change == "reverse":
        rows[3]["status"]["right_count"] = "0"
    elif change == "status":
        s["k1"]["state"] = "PENDING"
    elif change == "output":
        s["left_pwm"] = 1
    elif change == "stale":
        s["k1"]["age_ms"] = 300
    gate = StillWindow()
    with pytest.raises(ValueError):
        for row in rows:
            gate.feed(row)
