"""Offline boundary tests. No ROS graph or WebSocket is created."""
import sys

import pytest

import ros2_drive as bridge


PLAN = "WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w0050050F797"
ZERO = (0.,) * 6
START = 1_000_000_000
READY = dict(kind="pv_state", boot=99, session=2, stm=11, owner=0, phase="WAIT",
             left=0, right=0, lc=0, rc=0, k44=3, drive=True, dv1=True, fresh=True)
ACK = dict(kind="pv_ack", boot=99, session=2, accepted=True, q=1)
LIVE = dict(READY, phase="LINK", owner=2, source="ros2", sel=1, control=1)


def active():
    d = bridge.Drive(PLAN)
    assert d.update(READY, None, START) is None
    assert d.update(READY, (START, ZERO), START).startswith("BV,DV1_RUN,")
    assert d.update(dict(LIVE, phase="OPENING"), None, START) is None
    assert d.update(ACK, None, START) is None
    return d


def test_cli_offline(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["ros2_drive", "--endpoint", "ws://localhost/ws/ros2",
                                     "--topic", "/test", "--plan", PLAN])
    monkeypatch.setitem(sys.modules, "rclpy", None)
    monkeypatch.setitem(sys.modules, "websocket", None)
    bridge.main()
    assert "offline" in capsys.readouterr().out


@pytest.mark.parametrize("stamp,values", [(0, ZERO), (START+1, ZERO), (START-150_000_000, ZERO),
                                          (START, (.01, *ZERO[1:])), (START, ())])
def test_requires_fresh_zero(stamp, values):
    with pytest.raises(ValueError):
        bridge.Drive(PLAN).update(READY, (stamp, values), START)


@pytest.mark.parametrize("stamp", [START, START-1, START+200_000_002, START+1])
def test_bad_stamp_ends_once(stamp):
    d = active()
    end = d.update(LIVE, (stamp, ZERO), START+200_000_001)
    assert end.startswith("BV,RELEASE,")
    assert d.update(LIVE, (START+300_000_000, ZERO), START+300_000_000) is None
    assert d.release() is None


def test_fresh_turn_and_no_replay():
    d = active()
    msg = pytest.importorskip("geometry_msgs.msg").TwistStamped()
    msg.header.stamp.sec = 1
    msg.header.stamp.nanosec = 1
    msg.twist.angular.z = -.39
    command = d.update(LIVE, bridge.stamped(msg), START+13_000_002)
    assert command.endswith("l=500,r=-500,age=14")
    d.update(dict(ACK, q=2), None, START)
    assert d.update(LIVE, None, START+50_000_000) is None
    assert d.update(LIVE, bridge.stamped(msg), START+60_000_000).startswith("BV,RELEASE,")


@pytest.mark.parametrize("change", [dict(stm=12), dict(boot=7), dict(session=3), dict(source="browser"),
                                    dict(fresh=False), dict(owner=1), dict(control=7)])
def test_identity_cannot_change(change):
    d = active()
    assert d.update(LIVE, None, START) is None
    with pytest.raises(ValueError):
        d.update(dict(LIVE, **change), None, START)


def test_stop_evidence():
    d = active()
    stop = dict(LIVE, phase="LINK_OK", reason="RELEASE", state="STOPPED", still=[0xfffffffc, 96])
    with pytest.raises(ValueError):
        d.update(dict(stop, lc=1), None, START)
    assert d.update(stop, None, START) is None and d.finished
    assert d.release() is None
    with pytest.raises(RuntimeError, match="ESTOP"):
        active().update(dict(stop, phase="LINK_ABORTED", reason="ESTOP"), None, START)
