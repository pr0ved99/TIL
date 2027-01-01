"""Offline checks of the PC's S41 choice. No WS, serial port or ROS graph."""
from types import SimpleNamespace
import time

import pytest

import ros2_turn as turn
from ros2_start import StartWindow
from test_ros2_turn import Samples, session


def offered(ws, *, uptime=10200, ms=10600, age=10, ticket=124):
    old, idle = ws.queue[:2]
    status = dict(old, uptime_ms=uptime, pair41=dict(old["pair41"], ms=ms, age_ms=age))
    return [status, dict(idle, k44=ticket)]


def run(ws, clock, monkeypatch, *, source=None, held=None, note=None, window=None):
    # Keep real time for Python's threads and real stamps for the local zero.
    monkeypatch.setattr(turn, "time", SimpleNamespace(
        monotonic=lambda: clock[0], time_ns=time.time_ns))
    return turn.execute(ws, (9, 81), source or Samples(),
                        held or (lambda: len(ws.out) < 3), note or (lambda **kw: None),
                        lambda msg: None, seconds=5, window=window)


@pytest.mark.parametrize("age,expected", [(59, 123), (60, 124), (110, 124)])
def test_age_cutoff_and_exactly_one_run(age, expected, monkeypatch):
    ws = session()
    ws.queue[0]["pair41"]["age_ms"] = age
    if expected == 124:
        ws.queue[2:2] = offered(ws)
    assert run(ws, [0], monkeypatch) == "RELEASE"
    assert ws.out[1] == f"BV,DV1_RUN,b=9,s=3,q=1,k={expected},v={turn.turn_plan(5)}"
    assert len(ws.out) == 4 and "DV1_SET" in ws.out[2] and "RELEASE" in ws.out[3]


def test_http_anchor_and_late_delivery(monkeypatch):
    ws, clock, window = session(), [0], StartWindow()
    window.observe({"uptime_ms": 30131}, 0)
    window.observe({"uptime_ms": 30115}, 0)  # Slower response cannot reset the clock.
    ws.queue[:2] = offered(ws, uptime=30239, ms=33480, age=44, ticket=1)
    ws.queue[2:2] = [
        *offered(ws, uptime=30298, ms=33480, age=103, ticket=0),
        *offered(ws, uptime=30418, ms=33680, age=23, ticket=2),
    ]
    delay = iter([.165, .166, .185, .186, .292, .293])
    recv, notes = ws.recv, []

    def replay():
        clock[0] = next(delay, clock[0])
        return recv()

    ws.recv = replay
    assert run(ws, clock, monkeypatch, window=window,
               note=lambda **kw: notes.append(kw)) == "RELEASE"
    assert [x for x in notes if "skipped_k44" in x] == [
        dict(skipped_k44=1, s41_ms=33480, estimated_age_ms=102)]
    assert [x["estimated_age_ms"] for x in notes if "sent" in x and "DV1_RUN" in x["sent"]] == [29]
    assert ",q=1,k=2," in ws.out[1] and len(ws.out) == 4
    assert [x["twist"] for x in notes if "twist" in x] == [turn.ZERO, turn.TURN]


def test_expiry_during_zero_never_commits_old_request(monkeypatch):
    ws, clock, calls = session(), [0], []
    ws.queue[2:2] = offered(ws)

    class SlowZero(Samples):
        def _exchange(self, yaw, *, linear=0.0):
            calls.append(yaw)
            if len(calls) == 1:
                clock[0] += .060
            return super()._exchange(yaw, linear=linear)

    assert run(ws, clock, monkeypatch, source=SlowZero()) == "RELEASE"
    assert calls == [0, 0, -.39]
    assert len(ws.out) == 4 and ",q=1,k=124," in ws.out[1]


def test_same_offer_with_new_ticket_is_not_new_s41(monkeypatch):
    ws = session()
    ws.queue[0]["pair41"]["age_ms"] = 82
    ws.queue[2:2] = [*offered(ws, ms=10400), *offered(ws, uptime=10400, ticket=125)]
    assert run(ws, [0], monkeypatch) == "RELEASE"
    assert len(ws.out) == 4 and ",q=1,k=125," in ws.out[1]


@pytest.mark.parametrize("change", [
    {"session": 4}, {"k44": 123}, {"k44": True}, {"k44": -1}, {"stm": 82},
    {"owner": 1}, {"fresh": False}, {"left": 1}, {"dv1": False},
])
def test_changed_or_reused_permit_never_starts(monkeypatch, change):
    ws = session()
    ws.queue[0]["pair41"]["age_ms"] = 60
    ws.queue[2:2] = offered(ws)
    ws.queue[3].update(change)
    with pytest.raises(ValueError):
        run(ws, [0], monkeypatch)
    assert ws.out == ["HELLO"]


@pytest.mark.parametrize("field,value", [
    ("age_ms", None), ("age_ms", -1), ("age_ms", 20000), ("ms", True), ("ms", 10399),
])
def test_invalid_or_old_s41_aborts(monkeypatch, field, value):
    ws = session()
    ws.queue[0]["pair41"]["age_ms"] = 60
    ws.queue[2:2] = offered(ws)
    ws.queue[2]["pair41"][field] = value
    with pytest.raises(ValueError):
        run(ws, [0], monkeypatch)
    assert ws.out == ["HELLO"]


def test_s41_tick_wrap_accepts_new_sample(monkeypatch):
    ws = session()
    ws.queue[0]["pair41"].update(ms=0xffffff9c, age_ms=60)
    ws.queue[2:2] = offered(ws, ms=100)
    assert run(ws, [0], monkeypatch) == "RELEASE"
    assert ",q=1,k=124," in ws.out[1]


def test_no_fresh_ticket_does_not_renew_700ms(monkeypatch):
    ws, clock = session(), [0]
    ws.queue[0]["pair41"]["age_ms"] = 90
    ws.queue[2:2] = [*offered(ws, age=75), *offered(ws, ms=10800, ticket=125)]
    recv = ws.recv

    def late():
        clock[0] = next(times)
        return recv()

    times = iter([.1, .101, .3, .301, .68, .7])
    ws.recv = late
    with pytest.raises(turn.StartNotSent, match="no ticket"):
        run(ws, clock, monkeypatch)
    assert ws.out == ["HELLO"]


def test_deadline_expires_during_zero_even_with_fresh_offer(monkeypatch):
    ws, clock = session(), [0]
    recv = ws.recv

    def near_deadline():
        clock[0] = .690
        return recv()

    def after_zero(**event):
        if "twist" in event:
            clock[0] = .701

    ws.recv = near_deadline
    with pytest.raises(turn.StartNotSent, match="no ticket"):
        run(ws, clock, monkeypatch, note=after_zero)
    assert ws.out == ["HELLO"]


def test_key_up_during_wait_never_issues_start_or_release(monkeypatch):
    ws = session()
    ws.queue[0]["pair41"]["age_ms"] = 80
    ws.queue[2:2] = offered(ws)
    down = [True]

    def cancel(**event):
        if "skipped_k44" in event:
            down[0] = False

    with pytest.raises(ValueError, match="released before BEGIN"):
        run(ws, [0], monkeypatch, note=cancel, held=lambda: down[0])
    assert ws.out == ["HELLO"]


def test_key_up_before_write_has_no_side_effect(monkeypatch):
    ws = session()
    down = [True]
    validate = turn.validate

    def release(*args, **kwargs):
        down[0] = False
        return validate(*args, **kwargs)

    monkeypatch.setattr(turn, "validate", release)
    with pytest.raises(ValueError, match="released before BEGIN"):
        run(ws, [0], monkeypatch, held=lambda: down[0])
    assert ws.out == ["HELLO"]
