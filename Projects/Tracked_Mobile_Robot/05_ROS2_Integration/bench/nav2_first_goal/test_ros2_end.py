"""End-of-run SET crossing. Archive and simulated sockets only."""
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from ros2_drive import Drive
from ros2_turn import PLAN, TURN, ZERO
from test_ros2_drive import ACK, LIVE, READY, START, active
from test_ros2_turn import play, session

ARCHIVE = (Path(__file__).resolve().parents[3] / "assets/logs/sensor_design"
           / "2026-12-31_common_drive/ros2_turn_04/capture.zip")


def test_field_turn_04_stays_unconfirmed():
    """Use the recorded source stamps and ages. No LINK_OK was captured."""
    with ZipFile(ARCHIVE) as z:
        pc = list(map(json.loads, z.open("drive/turn.jsonl")))
    drive = Drive(PLAN)
    for i, row in enumerate(pc):
        if "received" not in row:
            continue
        sample, now, expected = None, 0, None
        if "stamp" in pc[i+1]:
            src = pc[i+1]
            sample = src["stamp"], tuple(src["twist"])
            expected = pc[i+2]["sent"]
            now = src["stamp"]
            if ",age=" in expected:
                now += int(expected.split(",age=")[1]) * 1_000_000
        assert drive.update(row["received"], sample, now) == expected
    assert (drive.q, drive.last_ack, drive.rejected_set) == (40, 39, 40)
    assert drive.closing and not drive.finished and drive.release() is None


def crossed():
    ws = session()
    ack = dict(ws.queue[5], accepted=False, finished_sel=0, aborted_sel=0)
    end = dict(ws.queue[-1], reason="TIME_LIMIT")
    off = dict(end, phase="LINK_STOP", state="OUTPUT_OFF", still=[0, 3200],
               left=166, right=-162, lc=440, rc=-480)
    ws.queue[5:] = [ws.queue[6], off, ack, ws.queue[0], end]
    return ws


def test_only_the_final_stop_report_completes_the_turn():
    ws = crossed()
    assert play(ws) == "TIME_LIMIT"
    assert len(ws.out) == 3 and "DV1_SET" in ws.out[-1] and not ws.queue


@pytest.mark.parametrize("change", [
    dict(q=1), dict(q=3), dict(q=2.0), dict(boot=10), dict(session=4),
    dict(aborted_sel=1), dict(finished_sel=1), dict(accepted=None),
])
def test_bad_ack_after_output_off(change):
    ws = crossed()
    ws.queue[7].update(change)
    with pytest.raises(ValueError):
        play(ws)
    assert len(ws.out) == 3


@pytest.mark.parametrize("change", [
    dict(phase="LINK"), dict(reason="ESTOP"), dict(state="ACCEPTED"),
    dict(control=3), dict(k44=1), dict(fresh=False), dict(reason="RELEASE"),
])
def test_rejection_requires_same_session_time_limit(change):
    ws = crossed()
    ws.queue[6].update(change)
    with pytest.raises(ValueError):
        play(ws)
    assert sum("DV1_SET" in s for s in ws.out) == 1


@pytest.mark.parametrize("change", [
    dict(phase="LINK"), dict(phase="LINK_ABORTED"), dict(reason="RELEASE"),
    dict(phase="LINK_UNCONFIRMED"), dict(state="OUTPUT_OFF"), dict(lc=1),
    dict(right=-1), dict(still=[3300,3399]), dict(fresh=False), dict(control=3),
])
def test_no_success_with_changed_or_incomplete_proof(change):
    ws = crossed()
    ws.queue[-1].update(change)
    with pytest.raises(ValueError):
        play(ws)
    assert len(ws.out) == 3


def test_rejection_before_end_remains_an_error():
    ws = crossed()
    ws.queue[6], ws.queue[7] = ws.queue[7], ws.queue[6]
    with pytest.raises(ValueError, match="acknowledgement"):
        play(ws)
    assert len(ws.out) == 4 and "RELEASE" in ws.out[-1]


def test_untimed_plan_cannot_use_time_limit_exception():
    drive = active()
    assert drive.update(LIVE, (START + 1, TURN), START + 1)
    end = dict(LIVE, phase="LINK_STOP", state="OUTPUT_OFF", reason="TIME_LIMIT", k44=0)
    drive.update(end, None, START + 2)
    with pytest.raises(ValueError, match="acknowledgement"):
        drive.update(dict(ACK, q=2, accepted=False, finished_sel=0, aborted_sel=0), None, START + 3)


def test_rejected_run_cannot_use_time_limit_exception():
    drive = Drive(PLAN)
    drive.update(READY, (START, ZERO), START)
    end = dict(LIVE, phase="LINK_STOP", state="OUTPUT_OFF", reason="TIME_LIMIT", k44=0)
    drive.update(end, None, START + 1)
    with pytest.raises(ValueError, match="acknowledgement"):
        drive.update(dict(ACK, accepted=False, finished_sel=0, aborted_sel=0), None, START + 2)


def test_duplicate_ack_fails():
    ws = crossed()
    ws.queue.insert(8, dict(ws.queue[7], accepted=True))
    with pytest.raises(ValueError, match="acknowledgement"):
        play(ws)
    assert len(ws.out) == 3


def test_rejected_release_is_not_a_late_set():
    ws = crossed()
    ws.queue.insert(5, dict(ws.queue[7], accepted=True))
    ws.queue[8].update(q=3)
    with pytest.raises(ValueError, match="acknowledgement"):
        play(ws, hold=lambda: len(ws.out) < 3)
    assert len(ws.out) == 4 and "RELEASE" in ws.out[-1]


def test_disconnect_before_confirmation():
    ws = crossed()
    del ws.queue[8:]
    with pytest.raises(IndexError):
        play(ws)
    assert len(ws.out) == 3
