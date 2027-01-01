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


def test_first_set_rejection_before_end_remains_an_error():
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


def test_turn10_preserves_all_writes_and_stays_unconfirmed():
    # Original socket ended without a RELEASE response or a stop report.
    archive = ARCHIVE.parents[2] / "2027-01-01_drive_refactor/ros2_turn_10/capture.zip"
    with ZipFile(archive) as z:
        pc = list(map(json.loads, z.open("drive/turn.jsonl")))
    assert pc[0]["plan"] == PLAN and not pc[0]["drop_control"]
    d = Drive(PLAN, observe_rejected_stop=True)
    writes = ["HELLO"]
    for i, row in enumerate(pc):
        if "received" not in row:
            continue
        sample, now = None, 0
        if "stamp" in pc[i+1]:
            src = pc[i+1]
            sample = src["stamp"], tuple(src["twist"])
            age = int(pc[i+2]["sent"].partition(",age=")[2] or 0)
            now = src["stamp"] + age * 1_000_000
        cmd = d.update(row["received"], sample, now)
        if cmd:
            writes.append(cmd)
    assert writes == [x["sent"] for x in pc if "sent" in x]
    assert (d.last_ack, d.rejected_set, d.q, d.rejected_release) == (38, 39, 40, None)
    assert d.closing and not d.finished and d.release() is None


def early_rejection(monkeypatch):
    # Give the second SET a fresh ticket. Queue a rejected RELEASE and
    # simulated board reports which were NOT captured by the real PC.
    import ros2_turn as turn
    ws = session()
    clock = [0.0]
    monkeypatch.setattr(turn.time, "monotonic", lambda: clock[0])
    recv = ws.recv

    def advance():
        clock[0] += .02
        return recv()

    ws.recv = advance
    active = dict(ws.queue[7], state="APPLIED", reason="NONE", k44=2)
    refused = dict(ws.queue[5], q=3, accepted=False, finished_sel=0, aborted_sel=0)
    stop = dict(ws.queue[-1], reason="TIME_LIMIT", tick=3400)
    off = dict(stop, phase="LINK_STOP", state="OUTPUT_OFF", tick=3000, still=[0, 0])
    ws.queue[7:] = [active, refused, dict(refused, q=4), ws.queue[0], off, stop]
    return ws


@pytest.mark.parametrize("snapshot_first", [False, True])
def test_drain_after_single_cleanup_release(monkeypatch, snapshot_first):
    ws = early_rejection(monkeypatch)
    if snapshot_first:
        ws.queue[9], ws.queue[11] = ws.queue[11], ws.queue[9]
    assert play(ws) == "TIME_LIMIT"
    assert [frame.split(",")[1] for frame in ws.out[1:]] == [
        "DV1_RUN", "DV1_SET", "DV1_SET", "RELEASE"]
    assert not ws.queue


@pytest.mark.parametrize("idx,change", [
    (9, dict(q=3)), (9, dict(q=5)), (9, dict(q=4.0)), (9, dict(accepted=True)),
    (9, dict(finished_sel=1)), (9, dict(aborted_sel=1)), (9, dict(session=1)),
    (11, dict(phase="LINK")), (11, dict(k44=1)), (11, dict(reason="ESTOP")),
    (11, dict(applied=0)), (11, dict(accepted=2)), (11, dict(applied=True)),
    (11, dict(fresh=False)), (11, dict(state="APPLIED")), (11, dict(boot=22)),
    (12, dict(tick=3499)), (12, dict(accepted=0)), (12, dict(lc=1)),
    (12, dict(still=[3299,3400])), (12, dict(reason="RELEASE")),
    (12, dict(control=12)), (12, dict(stm=44)), (12, dict(owner=2)),
    (12, dict(source="browser")), (12, dict(state="OUTPUT_OFF")),
])
def test_rejection_is_never_stop_evidence(monkeypatch, idx, change):
    ws = early_rejection(monkeypatch)
    ws.queue[idx].update(change)
    with pytest.raises(ValueError):
        play(ws)
    assert len(ws.out) == 5 and "RELEASE" in ws.out[-1]


@pytest.mark.parametrize("case", ["no_off", "no_end", "duplicate", "unarmed", "timeout"])
def test_rejected_stop_incomplete(monkeypatch, case):
    ws = early_rejection(monkeypatch)
    if case == "no_off":
        del ws.queue[11]
    elif case == "no_end":
        ws.queue.pop()
    elif case == "duplicate":
        ws.queue.insert(10, ws.queue[9])
    elif case == "unarmed":
        ws.queue[7].update(applied=0)
    else:
        ws.queue[12:12] = [ws.queue[10], ws.queue[11]] * 120
    with pytest.raises(IndexError if case == "no_end" else ValueError):
        play(ws)
    assert len(ws.out) == 5 and "RELEASE" in ws.out[-1]


def test_default_adapter_still_fails_immediately_after_motion():
    ws = session()
    d = Drive(PLAN)
    for i in (1, 2, 3, 4, 5):
        d.update(ws.queue[i], (START+i, ZERO if i == 1 else TURN), START+i)
    moving = dict(ws.queue[7], state="APPLIED", reason="NONE", k44=2)
    assert "q=3," in d.update(moving, (START+7, TURN), START+7)
    with pytest.raises(ValueError, match="acknowledgement"):
        d.update(dict(ws.queue[5], q=3, accepted=False, finished_sel=0, aborted_sel=0),
                 None, START+8)
    assert not d.finished and "q=4," in d.release() and d.release() is None
