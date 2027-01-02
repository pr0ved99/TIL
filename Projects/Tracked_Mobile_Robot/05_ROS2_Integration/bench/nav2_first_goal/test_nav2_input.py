"""PC-only action and velocity adapter tests. No robot endpoints or ROS graph."""
from concurrent.futures import Future
import json
from pathlib import Path
import re
from types import SimpleNamespace as Obj
from uuid import UUID

import pytest

from nav2_input import Nav2Input, NS_PER_MS
from test_ros2_drive import ACK, LIVE, READY, START

PLAN = "WGIFF9Oj2MCZ89Oj2MCZ8F_F_3wK0500508D55"
LOG = Path(__file__).resolve().parents[3] / "assets/logs/sensor_design"


def healthy_sensors():
    """Isolate action, writer and command timing tests from sensor timing."""
    return Obj(start=lambda: None, check=lambda: None)


def handle(goal="12345678123456781234567812345678"):
    future = Future()
    return Obj(accepted=True, status=2, goal_id=Obj(uuid=UUID(goal).bytes), get_result_async=lambda: future)


def twist(values=(.04, 0., 0., 0., 0., 0.)):
    x, y, z, wx, wy, wz = values
    return Obj(linear=Obj(x=x, y=y, z=z), angular=Obj(x=wx, y=wy, z=wz))


def active():
    clock = [START]
    x = Nav2Input(PLAN, sensors=healthy_sensors(), clock=lambda: clock[0])
    x.velocity(twist(), {"source_timestamp": START-1})
    assert x.accepted(handle(), READY).startswith("BV,DV1_RUN,")
    assert x.poll(ACK) is None and x.poll(LIVE) is None
    clock[0] += 40_000_000
    return x, clock


def test_rejected_completed_and_repeat():
    x = Nav2Input(PLAN, sensors=healthy_sensors())
    h = handle()
    h.accepted = False
    with pytest.raises(ValueError):
        x.accepted(h, READY)
    h.accepted = True
    h.get_result_async().set_result(None)
    with pytest.raises(ValueError):
        x.accepted(h, READY)
    assert not x.pc.drive.q
    x, _ = active()
    with pytest.raises(ValueError):
        x.accepted(handle(), READY)


@pytest.mark.parametrize("use_header", [True, False])
def test_fresh_only_preserve_stamp_and_no_replay(use_header):
    x, clock = active()
    def send(stamp):
        message = twist()
        if use_header:
            s, ns = divmod(stamp, 1_000_000_000)
            message = Obj(header=Obj(stamp=Obj(sec=s, nanosec=ns)), twist=message)
        x.velocity(message, {"source_timestamp": clock[0] if use_header else stamp})
    send(START-1)
    assert x.poll(LIVE) is None
    send(START+15_000_000)
    send(START+12_000_000)
    assert x.poll(LIVE).endswith("l=462,r=462,age=25")
    assert x.poll(dict(ACK, q=2)) is None
    send(START+15_000_000)
    assert x.poll(LIVE) is None
    clock[0] = START+215_000_000
    send(clock[0])  # A gap cannot be repaired by the arriving command.
    assert x.poll().startswith("BV,RELEASE,")
    assert x.pc.cause == "input_expired"
    assert x.poll(LIVE) is None


@pytest.mark.parametrize("info", [{}, {"source_timestamp":0}, {"source_timestamp":True},
                                   {"source_timestamp":START+41_000_000}])
def test_invalid_message_latches_before_pending_set(info):
    x, clock = active()
    x.velocity(twist(), {"source_timestamp":clock[0]-1})
    x.velocity(twist(), info)
    assert x.poll(LIVE).startswith("BV,RELEASE,")
    assert x.pc.cause == "invalid_input" and x.pc.pending is None


def test_cancel_in_flight_and_result_loss():
    x, clock = active()
    x.velocity(twist(), {"source_timestamp": clock[0]})
    assert x.poll(LIVE).startswith("BV,DV1_SET,")
    assert x.cancel().endswith("q=3,sel=1")
    assert x.cancel() is None
    assert x.poll(dict(ACK, q=2)) is None
    assert not x.pc.returned
    x, _ = active()
    x.result.set_exception(RuntimeError("action lost"))
    assert x.poll().startswith("BV,RELEASE,")
    assert x.pc.cause == "result_unavailable"


@pytest.mark.parametrize("status", [3, 4, 5, 6])
def test_status_closes_before_delayed_result(status):
    x, clock = active()
    x.velocity(twist(), {"source_timestamp":clock[0]})
    x.handle.status = status
    assert x.poll(LIVE).startswith("BV,RELEASE,")
    x.result.set_result(Obj(status=4, result=Obj(error_code=0)))
    assert x.poll(LIVE) is None and x.pc.cause != "succeeded"


def test_rollback_or_new_publisher():
    x, clock = active()
    clock[0] = START-1
    assert x.poll().startswith("BV,RELEASE,") and x.pc.cause == "clock"
    x, _ = active()
    x.node = Obj(get_publishers_info_by_topic=lambda topic: [])
    x.subscription = Obj(topic_name="smoothed")
    x.writer = b"earlier"
    assert x.poll().startswith("BV,RELEASE,") and x.pc.cause == "publisher_changed"


@pytest.mark.parametrize("repeat", ["", "recheck"])
@pytest.mark.parametrize("case", ["arrive", "travel", "cancel", "progress", "distance"])
def test_recorded_dv1(case, repeat):
    """Rebuild SETs using the upstream smooth input, not the target CPS log.

    Use the recorded simulation clock for both sides. The historical host fixture
    took its 5 ms step before offering a same-instant ROS message.
    """
    folder = LOG / ("2027-01-02_nav2_travel" if case == "travel" else
                    "2027-01-02_nav2_session") / repeat / case
    data = json.loads((folder/"session.json").read_text())
    timeline = json.loads((folder/"timeline.json").read_text())
    now = start = data["accepted_ns"]
    source = iter(e for e in timeline if e["kind"] == "smooth")
    sample = next(source)
    x = Nav2Input(data["ws"][0][1].split(",v=")[1], sensors=healthy_sensors(), clock=lambda: now)
    wire = x.accepted(handle(data["goal"]), data["idle"])
    link = data["views"][0][1]
    for elapsed, expected, q, accepted, _ in data["ws"]:
        now = start + elapsed*NS_PER_MS
        while sample and sample["sim_ns"] < min(now, data["stop_ns"]):
            x.velocity(twist(sample["value"]), {"source_timestamp":sample["sim_ns"]})
            sample = next(source, None)
        if expected.startswith("BV,DV1_SET,"):
            ticket = int(re.search(r",k=(\d+),", expected)[1])
            wire = x.poll(dict(link, k44=ticket))
        elif expected.startswith("BV,RELEASE,"):
            if case == "cancel":
                wire = x.cancel()
            else:
                _, status, code = data["result"]
                x.result.set_result(Obj(status=status, result=Obj(error_code=code)))
                wire = x.poll(link)
        assert wire == expected
        assert x.poll(dict(ACK, boot=link["boot"], session=link["session"],
                           q=q, accepted=accepted)) is None
    for elapsed, view in data["views"][1:]:
        now = start + elapsed*NS_PER_MS
        assert x.poll(view) is None
    assert x.pc.drive.finished and x.pc.cause == data["cause"]
    assert x.pc.returned == data["returned"]
    assert x.pc.abort_reason == data["abort"]
