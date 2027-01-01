"""Play recorded Nav2 commands through the ROS adapter and both native C hosts."""
import json
import os
from pathlib import Path
import sys

import pytest

from test_track183 import boards, bridge, driver, gate, old, profile  # noqa: F401
from test_pi_panel import wire

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "05_ROS2_Integration/bench/nav2_first_goal"))
from drive_wire import decode_set
from nav2_dv1_replay import MS, ZERO, Output, Playback, convert, metrics, read_run
from ros2_drive import Drive


def simulate(pair, rows):
    """5 ms UART ticks, 50 ms WS views. Only the fake HAL generates encoder counts."""
    stm, esp = pair
    esp(869, "^")  # select the ROS endpoint on the PC host
    seconds = 12  # Replay only. The longest PC recording spans 9.66 seconds.
    pc = Drive(wire(dirs="FF", seconds=seconds, cap=(180, 180)))
    stream = Playback(rows)
    start = released = returned = latest = None
    pending, replies, targets, uart, trace, feedback = [], [], [], [], [], []
    first_stop_view = None
    for t in range(320, 320 + (seconds + 3) * 1000, 5):
        now, ns = t + 550, t * MS
        payload = None
        if t == 320 or (not pc.finished and t % 50 == 0):
            view = old.snapshot(esp, now, 2)
            if start is None and view["phase"] == "LINK" and view["k44"]:
                start = t
            if view["phase"].startswith("LINK_") and first_stop_view is None:
                first_stop_view = view["state"]
        if start is not None and not pc.closing and not pc.finished:
            current = stream.advance((t-start)*MS)
            if stream.ended:
                payload = pc.release()
                assert payload and payload.startswith("BV,RELEASE,")
                released = t
            elif current is not None:
                latest = current
        if t == 320:
            # The saved goal starts with motion. Supply a separate, explicit
            # zero just for the control handshake, before the recording starts.
            payload = pc.update(view, (ns, ZERO), ns)
            assert payload.startswith("BV,DV1_RUN,")
        elif not t % 50 and payload is None and not pc.finished:
            sample = None if latest is None else (start*MS + latest.ns, latest.values)
            payload = pc.update(view, sample, ns)
            if payload:
                assert released is None and payload.startswith("BV,DV1_SET,")
                goals = convert(latest)
                assert f",l={goals[0]},r={goals[1]}," in payload
                targets.append((t, latest.ns, goals))
                latest = None
            if pc.finished:
                returned = t
        if payload:
            ack, = esp(now, "~2" + payload)  # pv_receive, including the actual WS reply
            ack = json.loads(ack)
            response = pc.update(ack, None, ns)
            assert ack["accepted"] and response is None

        outgoing = []
        for line in replies:
            outgoing.extend(esp(now, line))
        outgoing.extend(esp(now))
        left, right = map(int, stm.status[2:4])
        # A fixed signed count step exercises the observer, not vehicle dynamics.
        steps = (int(left > 0)-int(left < 0), int(right < 0)-int(right > 0))
        replies = stm(t, ("#" if t % 100 == 0 else ".") + "%d,%d" % steps)
        for line in pending:
            replies += stm(t, "$" if line == old.STOP else line)
        pending = [m for m in outgoing if m != "\x18"]
        uart.extend((t, line) for line in pending)
        feedback.extend((t, line) for line in replies if line.startswith("FEEDBACK,"))
        trace.append((t, *map(int, stm.status[2:4])))
        if returned and t >= returned + 500:
            break
    assert returned and pc.finished and pc.last_ack == pc.q, (view, stm.status)
    assert view["phase"] == "LINK_OK"
    assert view["state"] == "STOPPED" and view["reason"] == "RELEASE"
    assert view["still"][1] - view["still"][0] == 100
    assert not any(view[k] for k in ("left", "right", "lc", "rc"))
    assert all(abs(l) <= 180 and abs(r) <= 180 for _, l, r in trace)
    assert trace[-1][0] >= returned + 500
    assert targets and all(t < released for t, _, _ in targets)
    assert pc.q == len(targets) + 2  # RUN, each SET, RELEASE
    result, seen = verify_uart(targets, uart, feedback, start, released, returned)
    assert not any(l or r for t, l, r in trace if t >= start + result["off_ms"])
    result["first_stop_view"] = first_stop_view
    return result, trace, seen


def verify_uart(targets, uart, feedback, start, released, returned):
    """Check each transfer, then match the two end replies to the one RELEASE."""
    ages = []
    sent = [(t, decode_set((line + "\n").encode())) for t, line in uart if line.startswith("SET,")]
    for i, (source, transmitted) in enumerate(zip(targets, sent, strict=True), 1):
        tick, stamp, goals = source
        sent_at, (owner, ids, budget, left, right, _) = transmitted
        assert owner == "R" and ids[4] == i and (left, right) == goals
        assert tick <= sent_at < released
        if i > 1:
            assert stamp > targets[i-2][1]
        age = ((tick-start)*MS - stamp + MS-1) // MS
        assert 0 <= age < 200 and 0 < budget <= 200-age
        ages.append(age)

    # LINK_STOP can show the last SET reply while END is in flight.
    # Verify the terminal replies against END itself, then the final PC view.
    end, = [(t, line.split(",")) for t, line in uart if line.startswith("END,")]
    assert end[0] == released and end[1][7] == "RELEASE"
    responses = [(t, line.split(",")) for t, line in feedback]
    # An ordinary zero SET may first produce OUTPUT_OFF,NONE, still owned.
    zero_acks = [(t, row) for t, row in responses if row[12:14] == ["OUTPUT_OFF", "NONE"]]
    zero_sets = [frame for _, frame in sent if frame[3:5] == (0, 0)]
    for (t, row), frame in zip(zero_acks, zero_sets, strict=True):
        assert int(row[6], 16) == frame[1][3] and int(row[11], 16) == frame[1][4]
        assert t < released
    final = [(t, row) for t, row in responses if row[13] != "NONE"]
    (off, first), (stopped, last) = final
    assert released <= off < stopped <= returned
    for row, kind, state in [(first, "A", "OUTPUT_OFF"), (last, "E", "STOPPED")]:
        assert row[1:7] == end[1][1:7] and row[7:9] == [kind, end[1][-1]]
        assert row[12:14] == [state, "RELEASE"]
        assert int(row[10], 16) == len(sent)
        assert 0 < int(row[11], 16) <= len(sent)
    assert first[10:12] == last[10:12]
    applied = {}
    for t, row in responses:
        seq = int(row[11], 16)
        if seq:
            assert seq <= int(row[10], 16) <= len(sent)
            applied.setdefault(seq, t-start)
    assert max(applied) == int(last[11], 16)
    seen = [(t, seq, *targets[seq-1][2]) for seq, t in applied.items()]
    result = dict(sets=len(sent), zero_sets=len(zero_sets), max_input_age_ms=max(ages),
                  applied_ids_seen=len(applied),
                  last_applied=max(applied), release_ms=released-start, off_ms=off-start,
                  stopped_ms=stopped-start, link_ok_ms=returned-start)
    return result, seen


def save_case(name, result):
    if folder := os.environ.get("TMR_NAV2_REPLAY_DIR"):
        (Path(folder) / (name + ".json")).write_text(json.dumps(result, indent=2) + "\n")


@pytest.mark.parametrize("clock", ["sim_ns", "mono_ns"])
@pytest.mark.parametrize("radius", [30, 50])
@pytest.mark.parametrize("run", [1, 2, 3])
def test_goal(boards, radius, run, clock):
    rows = read_run(radius, run, clock)
    assert all(min(convert(r)) > 0 for r in rows if any(r.values))
    summary = metrics(rows)
    assert summary["turn_left"] and summary["turn_right"]
    assert summary["max_request_mm_s"] == 100
    assert 0 < summary["converted_mm"] < summary["request_mm"]
    result, trace, seen = simulate(boards, rows)
    assert 0 <= result["release_ms"] - summary["result_ms"] < 5
    assert result["sets"] <= summary["moving"] + 1
    assert any(l and r for _, l, r in trace)
    assert all(l >= 0 and r >= 0 for _, l, r in trace)
    assert any(l < r for _, _, l, r in seen) and any(l > r for _, _, l, r in seen)
    speeds = [l+r for _, _, l, r in seen if l or r]
    changes = [b-a for a, b in zip(speeds, speeds[1:])]
    assert min(changes) < 0 < max(changes)
    save_case(f"{radius}-{run}-{clock}", dict(radius_mm=radius, run=run, clock=clock,
                                             **summary, **result, seen=seen))


def test_synthetic_sign_changes(boards):
    axes = [(0.045, 0), (0., -.39), (-.045, 0), (0., .39)]
    rows = [Output((i*1500+j)*MS, (v, 0., 0., 0., 0., w))
            for i, (v, w) in enumerate(axes) for j in range(0, 1500, 50)]
    rows.append(Output(6000*MS, ZERO, True))
    result, trace, _ = simulate(boards, rows)
    phases = []
    for t, l, r in trace:
        sign = ((l > 0)-(l < 0), (r > 0)-(r < 0))
        if not phases or sign != phases[-1][1]:
            phases.append((t, sign))
    zero = (0, 0)
    assert [s for _, s in phases] == [zero, (1, 1), zero, (1, -1), zero,
                                      (-1, -1), zero, (-1, 1), zero]
    waits = [phases[i+1][0]-phases[i][0] for i in (2, 4, 6)]
    assert min(waits) >= 500
    save_case("synthetic", dict(**result, zero_intervals_ms=waits))


def test_nonzero_recording_is_not_a_start_permission(boards):
    _, esp = boards
    esp(869, "^")
    pc = Drive(wire(dirs="FF", seconds=12, cap=(180, 180)))
    view = old.snapshot(esp, 870, 2)
    for radius in (30, 50):
        for run in (1, 2, 3):
            row = read_run(radius, run, "sim_ns")[0]
            with pytest.raises(ValueError, match="fresh zero"):
                pc.update(view, (MS, row.values), MS)
    assert pc.q == 0


def test_only_latest_due_sample_and_no_rearm_after_result():
    a = Output(0, (.03, 0., 0., 0., 0., 0.))
    b = Output(0, (.04, 0., 0., 0., 0., 0.))
    pause = Output(50*MS, ZERO)
    stream = Playback([a, b, pause, Output(80*MS, ZERO, True), Output(90*MS, a.values)])
    assert stream.advance(0) is b
    assert stream.advance(49*MS) is None
    assert stream.advance(50*MS) is pause and not stream.ended
    assert stream.advance(80*MS) is None and stream.ended
    assert stream.advance(90*MS) is None
