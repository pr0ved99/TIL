"""Exercise stop ordering and both independent replies without a socket or ROS."""
from concurrent.futures import Future
from types import SimpleNamespace as Obj

import pytest

from nav2_input import Nav2Input
from nav2_motion import Motion
from test_nav2_input import PLAN, handle, healthy_sensors, twist
from test_ros2_drive import ACK, LIVE, READY, START

STOP = dict(LIVE, phase="LINK_OK", state="STOPPED", reason="RELEASE", still=[500, 600])
MS = 1_000_000


def setup_motion(sensors=None):
    now = [START]
    events = []
    h = handle()
    canceled = Future()

    def rpc():
        events.append("rpc")
        return canceled

    h.cancel_goal_async = rpc
    a = Nav2Input(PLAN, sensors=sensors or healthy_sensors(), clock=lambda: now[0])
    runner = Motion(a, lambda frame: events.append(frame.split(",")[1]), steady=lambda: now[0])
    return runner, h, now, events, canceled


def ready():
    runner, h, now, events, canceled = setup_motion()
    runner.start(h, READY)
    runner.poll(ACK)
    now[0] += 50*MS
    runner.adapter.velocity(twist(), {"source_timestamp": now[0]})
    runner.poll(LIVE)
    assert events == ["DV1_RUN", "DV1_SET"]
    return runner, h, now, events, canceled


def result(h, status, code=0):
    h.get_result_async().set_result(Obj(status=status, result=Obj(error_code=code)))


@pytest.mark.parametrize("status_first", [True, False])
def test_arrival_requires_both_replies(status_first):
    r, h, _, events, _ = ready()
    if status_first:
        h.status = 4
    else:
        result(h, 4)
    r.poll(dict(ACK, q=2))
    assert not r.complete and events[-1] == "RELEASE"
    r.poll(dict(ACK, q=3))
    assert not r.arrived
    r.poll(STOP)
    if status_first:
        assert not r.complete
        result(h, 4)
        r.poll()
    assert r.complete and r.arrived and r.pc.returned
    r.poll(LIVE)
    with pytest.raises(ValueError):
        r.start(handle(), READY)
    assert events == ["DV1_RUN", "DV1_SET", "RELEASE"]


def test_cancel_beats_queued_velocity_and_observes_result_first():
    r, h, now, events, canceled = ready()
    now[0] += 10*MS
    r.adapter.velocity(twist(), {"source_timestamp": now[0]})
    r.poll(dict(ACK, q=2), cancel=True)
    assert r.pc.pending is None
    assert events[-2:] == ["RELEASE", "rpc"]
    canceled.set_result(Obj(return_code=0, goals_canceling=[h]))
    result(h, 5)
    r.poll(dict(ACK, q=3), cancel=True)
    assert not r.complete
    r.poll(STOP)
    assert r.complete and not r.arrived and r.pc.returned
    assert events.count("rpc") == events.count("RELEASE") == 1


@pytest.mark.parametrize("missing", ["state", "ack"])
def test_late_reply_does_not_renew_deadline(missing):
    r, _, now, events, _ = ready()
    if missing == "state":
        r.poll(dict(ACK, q=2))
    now[0] += 199*MS
    r.adapter.velocity(twist(), {"source_timestamp": now[0]})
    r.poll(LIVE if missing == "ack" else None)
    assert not r.pc.cause
    now[0] += MS
    r.poll(LIVE if missing == "state" else dict(ACK, q=2))
    assert r.pc.cause == missing+"_timeout" and events[-2:] == ["RELEASE", "rpc"]
    now[0] += 3000*MS
    with pytest.raises(TimeoutError):
        r.poll()
    assert r.failed and not r.complete and not r.arrived


def test_wrong_cancel_uuid_cannot_confirm():
    r, h, _, _, canceled = ready()
    r.poll(cancel=True)
    canceled.set_result(Obj(return_code=0, goals_canceling=[handle("1"*32)]))
    result(h, 5)
    with pytest.raises(RuntimeError, match="unconfirmed"):
        r.poll()
    assert not r.complete and r.failed


def test_sensor_preflight_rejects_accepted_goal_without_run():
    from nav2_sensors import Nav2Sensors
    r, h, _, events, _ = setup_motion(Nav2Sensors())
    with pytest.raises(ValueError, match="missing"):
        r.start(h, READY)
    assert r.failed and events == ["rpc"]


def test_incomplete_stop_never_marks_arrival():
    r, h, _, events, _ = ready()
    result(h, 4)
    r.poll(dict(ACK, q=2))
    r.poll(dict(ACK, q=3))
    with pytest.raises(ValueError, match="incomplete stop"):
        r.poll(dict(STOP, rc=1))
    assert not r.complete and not r.arrived
    with pytest.raises(RuntimeError):
        r.poll(STOP)
    assert events.count("RELEASE") == 1


def test_aborted_goal_is_settled_without_claiming_arrival():
    r, h, _, events, _ = ready()
    result(h, 6, 105)
    r.poll(dict(ACK, q=2))
    r.poll(dict(ACK, q=3))
    r.poll(STOP)
    assert r.complete and not r.arrived and r.outcome == "aborted"
    assert events[-1] == "RELEASE" and "rpc" not in events


def test_failed_send_is_not_retried_and_cancels_goal():
    r, h, now, events, _ = setup_motion()

    def broken(frame):
        events.append("attempt")
        raise OSError("disconnected")

    r.start(h, READY)
    r.poll(ACK)
    r.write = broken
    now[0] += 50*MS
    r.adapter.velocity(twist(), {"source_timestamp": now[0]})
    with pytest.raises(OSError):
        r.poll(LIVE)
    with pytest.raises(RuntimeError):
        r.poll()
    assert events == ["DV1_RUN", "attempt", "rpc"] and not r.complete


def test_bad_ack_stops_and_cancels_once():
    r, _, _, events, _ = ready()
    with pytest.raises(ValueError, match="acknowledgement"):
        r.poll(dict(ACK, q=10))
    assert events[-2:] == ["RELEASE", "rpc"] and r.failed and not r.complete


LIMIT_OFF = dict(LIVE, phase="LINK_STOP", state="OUTPUT_OFF", reason="TIME_LIMIT",
                 k44=0, tick=500, accepted=1, applied=1, counts=["5", "7"])
LIMIT_STOP = dict(LIMIT_OFF, phase="LINK_OK", state="STOPPED", tick=700, still=[500, 600])


@pytest.mark.parametrize("status", [4, 5])
def test_autonomous_limit_drains_but_cannot_arrive(status):
    r, h, now, events, canceled = ready()
    r.poll(dict(ACK, q=2))
    r.poll(LIMIT_OFF)
    assert r.pc.cause == "controller_stop" and events == ["DV1_RUN", "DV1_SET", "rpc"]
    r.adapter.velocity(twist(), {"source_timestamp": now[0]+1})
    r.poll(dict(LIMIT_OFF, tick=600))
    r.poll(LIMIT_STOP)
    assert r.pc.limit_confirmed and not r.complete
    canceled.set_result(Obj(return_code=0, goals_canceling=[h]))
    result(h, status)
    r.poll()
    assert r.complete and r.outcome == "time_limit"
    assert not r.arrived and not r.pc.returned and not r.pc.pending
    assert events == ["DV1_RUN", "DV1_SET", "rpc"]


@pytest.mark.parametrize("bad", [dict(tick=800), dict(accepted=2), dict(applied=0),
                                  dict(counts=["5", "8"]), dict(counts=None),
                                  dict(tick=600, counts=["--5", "7"]),
                                  dict(tick=600, counts=["５", "7"]),
                                  dict(tick=600, counts=["5", str(2**63)]),
                                  dict(still=[500., 600.]), dict(still=[500, 600, 700]),
                                  dict(still=[2**32+500, 2**32+600]),
                                  dict(owner=1), dict(k44=1), dict(still=[200, 300]),
                                  dict(lc=1), dict(tick=-1), dict(reason="RELEASE"), dict(control=3)])
def test_mismatched_limit_evidence_fails_closed(bad):
    r, _, _, events, _ = ready()
    r.poll(dict(ACK, q=2))
    r.poll(LIMIT_OFF)
    r.poll(dict(LIMIT_OFF, tick=600))
    with pytest.raises((ValueError, RuntimeError)):
        r.poll(dict(LIMIT_STOP, **bad))
    assert r.failed and not r.pc.limit_confirmed and not r.complete
    assert events.count("rpc") == 1 and "RELEASE" not in events


@pytest.mark.parametrize("off,ack", [(False, True), (True, False)])
def test_missing_limit_or_ack_is_not_a_stop_confirmation(off, ack):
    r, _, _, events, _ = ready()
    if ack:
        r.poll(dict(ACK, q=2))
    with pytest.raises(RuntimeError):
        r.poll(LIMIT_OFF if off else LIMIT_STOP)
    assert r.failed and not r.pc.limit_confirmed and not r.complete


@pytest.mark.parametrize("status", [4, 5])
def test_confirmed_controller_abort_drains_without_success(status):
    r, h, _, events, canceled = ready()
    r.poll(dict(ACK, q=2))
    r.poll(dict(LIMIT_OFF, reason="TARGET_EXPIRED"))
    r.poll(dict(LIMIT_STOP, phase="LINK_ABORTED", reason="TARGET_EXPIRED"))
    assert r.pc.drive.finished and not r.complete and not r.pc.returned
    assert r.pc.abort_reason == "TARGET_EXPIRED"
    canceled.set_result(Obj(return_code=0, goals_canceling=[h]))
    result(h, status)
    r.poll()
    assert r.complete and not r.arrived and r.outcome == "controller_abort"
    assert events == ["DV1_RUN", "DV1_SET", "rpc"]


def test_unverified_controller_abort_cannot_complete():
    r, _, _, _, _ = ready()
    r.poll(dict(ACK, q=2))
    r.poll(dict(LIMIT_OFF, reason="TARGET_EXPIRED"))
    with pytest.raises(ValueError, match="incomplete stop evidence"):
        r.poll(dict(LIMIT_STOP, phase="LINK_ABORTED", reason="TARGET_EXPIRED", lc=5))
    assert not r.complete and not r.pc.abort_reason and r.failed
