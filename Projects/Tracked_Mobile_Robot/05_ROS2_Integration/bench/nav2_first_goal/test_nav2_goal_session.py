"""Local goal lifecycle checks. No topic, device or network connection."""
import pytest

from nav2_goal_session import GoalSession, ZERO
from test_ros2_drive import READY, ACK, LIVE, START, PLAN

MOVE = (.04, *ZERO[1:])
END = dict(LIVE, phase="LINK_OK", state="STOPPED", reason="RELEASE", still=[500, 600])


def started():
    pc = GoalSession(PLAN)
    assert not pc.offer("A", START-1, MOVE)
    assert pc.start("A", READY, START).startswith("BV,DV1_RUN,")
    assert pc.receive(ACK, START) is None
    return pc


def test_only_one_owner_with_one_latest_sample():
    pc = started()
    with pytest.raises(RuntimeError):
        pc.start("A", READY, START)
    assert not pc.offer("B", START+4, MOVE)
    assert not pc.offer("A", START, MOVE)
    assert pc.stop("B", "cancel") is None
    assert pc.offer("A", START+1, MOVE)
    assert pc.offer("A", START+3, ZERO)
    assert not pc.offer("A", START+2, MOVE)
    assert ",l=0,r=0," in pc.receive(LIVE, START+4)
    assert not pc.cause
    pc.receive(dict(ACK, q=2), START+5)
    assert pc.receive(LIVE, START+6) is None
    assert pc.offer("A", START+7, MOVE)
    assert ",l=462,r=462," in pc.receive(LIVE, START+8)


@pytest.mark.parametrize("cause", ["cancel", "failed", "succeeded"])
def test_latch_discards_queued_and_delayed_commands(cause):
    pc = started()
    assert pc.offer("A", START+1, MOVE)
    assert pc.stop("A", cause).startswith("BV,RELEASE,")
    assert pc.pending is None and not pc.offer("A", START+2, MOVE)
    assert pc.stop("A", "late") is None
    pc.receive(dict(ACK, q=2), START+5)
    assert pc.receive(LIVE, START+6) is None and not pc.returned
    assert pc.receive(END, START+7) is None and pc.returned
    assert pc.cause == cause and not pc.offer("A", START+8, MOVE)
    with pytest.raises(RuntimeError):
        pc.start("B", READY, START+9)


@pytest.mark.parametrize("sample", [START+1, START+250_000_001])
def test_bad_age_cancels_once(sample):
    pc = started()
    assert pc.offer("A", sample, MOVE)
    assert pc.receive(LIVE, START+250_000_000).startswith("BV,RELEASE,")
    assert pc.stop("A", "cancel") is None
    assert pc.cause == "invalid_or_expired_target"


def test_missing_release_ack_is_not_success():
    pc = started()
    pc.stop("A", "cancel")
    with pytest.raises(RuntimeError, match="unexpected session termination"):
        pc.receive(END, START+1)
    assert not pc.returned


def test_controller_trip_cannot_be_reported_as_success():
    pc = started()
    pc.receive(dict(LIVE, phase="LINK_STOP", reason="FAULT"), START+1)
    assert pc.cause == "controller_stop" and not pc.offer("A", START+2, MOVE)
    assert pc.stop("A", "cancel") is None
    assert pc.receive(dict(END, phase="LINK_ABORTED", reason="FAULT"), START+3) is None
    assert pc.drive.finished and pc.abort_reason == "FAULT" and not pc.returned
    assert pc.receive(END, START+4) is None and not pc.returned
