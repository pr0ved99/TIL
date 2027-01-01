"""Offline ROS adapter, interlock, and one-shot UI checks with no hardware endpoint."""

from datetime import datetime, timezone
import gc
import json
import os
import socket
import sys
import threading
import time
from types import SimpleNamespace

import pytest

import ros2_turn as turn
from test_ros2_zero import Loop


class Samples:
    def _exchange(self, yaw, *, linear=0.0):
        return time.time_ns(), (linear, 0.0, 0.0, 0.0, 0.0, yaw)


def session():
    ws = Loop()
    ws.queue[0].update(uptime_ms=10000)
    ws.queue[0]["pair41"].update(drive=True, ms=10400, age_ms=1)
    ws.queue[6]["pair41"]["drive"] = True
    ws.queue[6].update(left_pwm=150, right_pwm=-150)
    for v in ws.queue:
        if v.get("kind") == "pv_state" and v.get("accepted"):
            v["goal"] = [500, -500]
    return ws


def play(ws, source=None, hold=lambda: True, *, seconds=2):
    return turn.execute(
        ws, (9, 81), source or Samples(), hold, lambda **kw: None, lambda s: None,
        seconds=seconds,
    )


def test_turn():
    ws = session()
    del ws.queue[8]
    ws.queue[-1]["reason"] = "TIME_LIMIT"
    assert play(ws) == "TIME_LIMIT"
    assert (
        len(ws.out) == 3 and ws.out[0] == "HELLO" and ws.out[1].endswith(turn.EXPECTED)
    )
    assert ",l=500,r=-500," in ws.out[-1]


def queued_wait(ws, **change):
    # 04:24:07: two status/WAIT pairs arrived only 10 ms apart. The second
    # crossed RUN, before pv_ack(1). No owner or speed existed at that point.
    view = dict(ws.queue[1], sel=0, reason="", k44=0, wait44=True)
    view.update(change)
    return [ws.queue[0], view]


@pytest.mark.parametrize("change", [
    {}, dict(boot=10), dict(stm=82), dict(session=4), dict(owner=4),
    dict(source="browser"), dict(control=1), dict(reason="link_inputs"),
])
def test_uncommitted_begin_diagnosis_does_not_retry(change):
    ws = session()
    failure = dict(ws.queue[3], phase="LINK_UNCONFIRMED", reason="begin_timeout",
                   stm=0, control=0, accepted=0, applied=0, state="NONE")
    failure.update(change)
    ws.queue[3:] = [ws.queue[0], failure]
    ws.queue[2:2] = queued_wait(ws)
    with pytest.raises(ValueError) as error:
        play(ws, seconds=5)
    if change:
        assert str(error.value) == "boards changed"
    else:
        assert isinstance(error.value, turn.BeginTimeout)
        assert str(error.value) == "begin_timeout"
    assert ws.out == ["HELLO", f"BV,DV1_RUN,b=9,s=3,q=1,k=123,v={turn.turn_plan(5)}",
                      "BV,RELEASE,b=9,s=3,q=2,sel=1"]


def test_wait_before_ack_does_not_resend_or_sample():
    ws = session()
    del ws.queue[8]
    ws.queue[-1]["reason"] = "TIME_LIMIT"
    ws.queue[2:2] = queued_wait(ws) + queued_wait(ws, k44=125, wait44=False)
    recv = ws.recv
    calls = []

    class Check(Samples):
        def _exchange(self, yaw, *, linear=0.0):
            calls.append(yaw)
            return super()._exchange(yaw, linear=linear)

    def before_recv():
        if ws.queue[0].get("q") == 1:
            assert calls == [0.0] and len(ws.out) == 2
        return recv()

    ws.recv = before_recv
    assert play(ws, Check()) == "TIME_LIMIT"
    assert calls == [0.0, -0.39]
    assert len(ws.out) == 3 and ",q=1," in ws.out[1] and ",q=2," in ws.out[2]
    assert ",k=123,sel=1,l=500,r=-500," in ws.out[2]


@pytest.mark.parametrize(
    "change",
    [
        dict(boot=10),
        dict(stm=82),
        dict(session=4),
        dict(owner=3),
        dict(owner=7),
        dict(sel=1),
        dict(source="browser"),
        dict(control=1),
        dict(reason="fault"),
        dict(left=1),
        dict(right=-1),
        dict(lc=1),
        dict(rc=-1),
        dict(fresh=False),
        dict(drive=False),
        dict(dv1=False),
        dict(wait44=False),
    ],
)
def test_invalid_queued_wait_closes(change):
    ws = session()
    ws.queue[2:2] = queued_wait(ws, **change)
    with pytest.raises(ValueError):
        play(ws)
    assert len(ws.out) == 3 and ws.out[-1].startswith("BV,RELEASE,")


@pytest.mark.parametrize("at", ["ack", "opening", "link"])
def test_wait_cannot_replace_owner(at):
    ws = session()
    waiting = queued_wait(ws)
    if at == "opening":
        ws.queue[2], ws.queue[3] = ws.queue[3], ws.queue[2]
    i = 6 if at == "link" else 3
    ws.queue[i:i] = waiting
    with pytest.raises(ValueError, match="unexpected WAIT"):
        play(ws)
    assert ws.out[-1].startswith("BV,RELEASE,")
    assert sum("DV1_SET" in x for x in ws.out) == int(at == "link")


def test_repeated_wait_never_extends_window(monkeypatch):
    ws = session()
    now = [0.0]
    monkeypatch.setattr(turn.time, "monotonic", lambda: now[0])
    recv = ws.recv
    waiting = queued_wait(ws)
    ws.queue[2:2] = waiting * 2

    def advance():
        if len(ws.out) == 2 and ws.queue[0].get("kind") == "pv_state":
            now[0] += 0.09
        return recv()

    ws.recv = advance
    with pytest.raises(TimeoutError, match="WAIT persisted"):
        play(ws)
    assert now[0] == 0.18 and len(ws.out) == 3 and "RELEASE" in ws.out[2]


@pytest.mark.parametrize("stop", ["lost", "reject"])
def test_wait_is_not_an_ack(stop):
    ws = session()
    if stop == "lost":
        del ws.queue[2:]
    else:
        ws.queue[2]["accepted"] = False
    ws.queue[2:2] = queued_wait(ws)
    with pytest.raises(IndexError if stop == "lost" else ValueError):
        play(ws)
    assert len(ws.out) == 3 and ws.out[2].startswith("BV,RELEASE,")


def test_release_while_waiting_for_ack():
    ws = session()
    waiting = queued_wait(ws)
    ws.queue[2:2] = waiting
    recv = ws.recv
    held = True

    def let_go():
        nonlocal held
        if ws.queue[0] is waiting[1]:
            held = False
        if ws.queue[0].get("q") == 1:
            assert len(ws.out) == 3 and ws.out[2].startswith("BV,RELEASE,")
            raise EOFError("connection closed after release")
        return recv()

    ws.recv = let_go
    with pytest.raises(EOFError):
        play(ws, hold=lambda: held)
    assert len(ws.out) == 3


@pytest.mark.parametrize("seconds", [2, 5])
def test_release(seconds):
    ws = session()
    assert play(ws, hold=lambda: len(ws.out) < 3, seconds=seconds) == "RELEASE"
    assert ws.out[1].endswith(turn.turn_plan(seconds))
    assert len(ws.out) == 4 and "RELEASE" in ws.out[-1]


def test_only_duration_changes():
    def config(sec):
        return {k: v for k, v in turn.settings(turn.turn_plan(sec)).items()
                if k not in ("wire", "seconds")}

    assert turn.turn_plan(2) == turn.PLAN
    assert config(5) == config(2)
    d = turn.Drive(turn.turn_plan(5))
    d.boot, d.ws, d.q = 9, 3, 1
    frame = "BV,DV1_RUN,b=9,s=3,q=1,k=1,v=" + d.plan
    assert turn.validate(d, frame, 5) == frame
    with pytest.raises(ValueError):
        turn.validate(d, frame)
    with pytest.raises(ValueError):
        turn.validate(d, frame.replace(d.plan, turn.PLAN), 5)


@pytest.mark.parametrize("seconds", [0, 3, 6, 5.0])
def test_unapproved_duration_never_writes(seconds):
    ws = session()
    with pytest.raises(ValueError, match="wrong turn duration"):
        play(ws, seconds=seconds)
    assert not ws.out


@pytest.mark.parametrize("outcome", ["RELEASE", "FAULT", "disconnect"])
def test_release_during_blocked_set_ack(outcome):
    """Turn 06. The final SET ACK cannot be a prerequisite for cancellation."""
    ws = session()
    recv, send = ws.recv, ws.send
    up, sent = threading.Event(), threading.Event()
    issuer = threading.get_ident()

    def delayed_ack():
        if ws.queue[0].get("q") == 2:
            up.set()
            # Remove clock races: withhold the ACK until we see RELEASE.
            assert sent.wait(0.5), "RELEASE waited for SET ACK"
            if outcome == "disconnect":
                raise EOFError("no stop response")
        return recv()

    def write(wire):
        assert threading.get_ident() == issuer
        send(wire)
        if wire.startswith("BV,RELEASE,"):
            sent.set()

    ws.recv, ws.send = delayed_ack, write
    if outcome == "FAULT":
        ws.queue[-1].update(phase="LINK_ABORTED", reason="FAULT")
    def hold():
        return not up.is_set()

    if outcome == "RELEASE":
        assert play(ws, hold=hold) == "RELEASE"
    elif outcome == "FAULT":
        with pytest.raises(RuntimeError, match="stop confirmed: FAULT"):
            play(ws, hold=hold)
    else:
        with pytest.raises(EOFError, match="no stop response"):
            play(ws, hold=hold)
    assert [m.split(",")[1] for m in ws.out[1:]] == ["DV1_RUN", "DV1_SET", "RELEASE"]
    assert ws.out[-1].endswith("q=3,sel=1")


def test_release_while_websocket_frame_is_partial():
    """Exercise the actual WebSocket client's read/write locks over local sockets."""
    websocket = pytest.importorskip("websocket")
    ws = session()
    up = threading.Event()
    client, server = socket.socketpair()
    with client, server:
        rx, tx = websocket.WebSocket(), websocket.WebSocket()
        rx.sock, tx.sock = client, server
        client.settimeout(0.5)
        server.settimeout(0.5)
        recv, send = ws.recv, ws.send
        ack = websocket.ABNF.create_frame(
            json.dumps(ws.queue[5]), websocket.ABNF.OPCODE_TEXT
        )
        ack.mask_value = 0
        frame = ack.format()

        def read():
            if ws.queue[0].get("q") != 2:
                return recv()
            ws.queue.pop(0)
            server.sendall(frame[:-1])
            up.set()
            return rx.recv()

        def write(msg):
            send(msg)
            if msg.startswith("BV,RELEASE,"):
                rx.send(msg)
                assert tx.recv() == msg
                server.sendall(frame[-1:])

        ws.recv, ws.send = read, write
        assert play(ws, hold=lambda: not up.is_set()) == "RELEASE"
        assert len(ws.out) == 4


def test_release_during_dds():
    ws = session()
    held = True

    class LetGo(Samples):
        def _exchange(self, yaw, *, linear=0.0):
            nonlocal held
            held = not yaw
            return super()._exchange(yaw, linear=linear)

    with pytest.raises((ValueError, IndexError)):
        play(ws, LetGo(), lambda: held)
    assert not any("DV1_SET" in m for m in ws.out) and "RELEASE" in ws.out[-1]


def test_button_up_after_set_encoding_leaves_no_ack_gap(monkeypatch):
    ws = session()
    # The server sees RUN and RELEASE only. Its next ACK has to be q=2.
    del ws.queue[8]
    for row in ws.queue:
        if row.get("kind") == "pv_state" and row.get("source") == "ros2":
            row.update(accepted=0, applied=0, goal=[0, 0])
    ws.queue[6].update(left_pwm=0, right_pwm=0)
    held = True
    update = turn.Drive.update

    def cancel_after_encoding(*args):
        nonlocal held
        wire = update(*args)
        if wire and wire.startswith("BV,DV1_SET,"):
            held = False
        return wire

    monkeypatch.setattr(turn.Drive, "update", cancel_after_encoding)
    assert play(ws, hold=lambda: held) == "RELEASE"
    assert len(ws.out) == 3 and ws.out[-1] == "BV,RELEASE,b=9,s=3,q=2,sel=1"


def test_not_pressed():
    ws = session()
    with pytest.raises(ValueError):
        play(ws, hold=lambda: False)
    assert not ws.out


@pytest.mark.parametrize(
    "index,changes",
    [
        (0, dict(boot_id=100)),
        (0, dict(state="FAULT")),
        (0, dict(stm_stale=True)),
        (1, dict(owner=1)),
        (1, dict(lc=1)),
        (2, dict(accepted=False)),
        (4, dict(session=9)),
        (4, dict(source="browser")),
        (4, dict(stm=123)),
        (6, dict(right_pwm=150)),
        (6, dict(left_pwm=181)),
        (6, dict(encoder_valid=False)),
        (6, dict(stm_age_ms=300)),
        (6, dict(state="FAULT")),
        (6, dict(stm_connected=False)),
        (6, dict(k1=dict(valid=False))),
        (6, dict(boot_id=91)),
    ],
)
def test_guard(index, changes):
    ws = session()
    ws.queue[index].update(changes)
    with pytest.raises(ValueError):
        play(ws)
    if index <= 4:
        assert not any("DV1_SET" in m for m in ws.out)
    else:
        assert "RELEASE" in ws.out[-1]


def test_lost_connection():
    ws = session()
    del ws.queue[5:]
    with pytest.raises(IndexError):
        play(ws)
    assert sum("DV1_SET" in m for m in ws.out) == 1 and "RELEASE" in ws.out[-1]


@pytest.mark.parametrize("write_lost", [False, True])
def test_disconnect_after_set_never_reopens_or_confirms(tmp_path, monkeypatch, write_lost):
    ws = session()
    connect, close = [], []
    recv, send = ws.recv, ws.send

    def opened(*args, **kwargs):
        connect.append(args)
        return ws

    def disconnected():
        if len(ws.out) >= 3:
            raise ConnectionResetError("lost after SET")
        return recv()

    def write(msg):
        send(msg)
        if write_lost and msg.startswith("BV,RELEASE,"):
            raise BrokenPipeError("release not delivered")

    monkeypatch.setattr(turn, "only_monitor", lambda: True)
    write_status(tmp_path)
    monkeypatch.setitem(sys.modules, "websocket", SimpleNamespace(create_connection=opened))
    ws.recv, ws.send = disconnected, write
    ws.close = lambda **kwargs: close.append(kwargs)
    with pytest.raises(BrokenPipeError if write_lost else ConnectionResetError):
        turn.run(tmp_path, Samples(), (9, 81), lambda: True, lambda msg: None)
    assert len(connect) == len(close) == 1
    assert [s.split(",")[1] for s in ws.out[1:]] == ["DV1_RUN", "DV1_SET", "RELEASE"]
    rows = [json.loads(s) for s in (tmp_path / "turn.jsonl").read_text().splitlines()]
    assert "error" in rows[-1] and not any(r.get("done") for r in rows)
    assert sum("sent" in r for r in rows) == (3 if write_lost else 4)


@pytest.mark.parametrize("age", [0, 1, 99, 100, 200])
def test_whitelist(age):
    d = turn.Drive(turn.PLAN)
    d.boot, d.ws, d.q = 9, 3, 2
    w = f"BV,DV1_SET,b=9,s=3,q=2,k=1,sel=1,l=500,r=-500,age={age}"
    if age < 100:
        assert turn.validate(d, w) == w
    else:
        with pytest.raises(ValueError):
            turn.validate(d, w)
    with pytest.raises(ValueError):
        turn.validate(d, w.replace("l=500", "l=501"))


def write_status(folder, n=18):
    base = session().queue[0]
    now = time.time()
    with (folder / "status.jsonl").open("w") as f:
        for i in range(n):
            t = datetime.fromtimestamp(now - (n - i) * 0.15, tz=timezone.utc)
            print(
                json.dumps(
                    dict(base, stm_t_ms=150 * i, uptime_ms=9500 - (n - i) * 150,
                         local_time=t.isoformat(), last_seq=22)
                ),
                file=f,
            )
    (folder / "rx.time").write_text("opened test\n")
    (folder / "raw.bin").write_bytes(b"test")


def test_ready(tmp_path):
    write_status(tmp_path, 10)
    with pytest.raises(ValueError):
        turn.ready(tmp_path)
    write_status(tmp_path)
    assert turn.ready(tmp_path) == (9, 81)
    with pytest.raises(ValueError):
        turn.ready(tmp_path, time.time() + 0.7)
    (tmp_path / "trial-prior.json").touch()
    with pytest.raises(ValueError):
        turn.ready(tmp_path)


@pytest.mark.skipif(os.environ.get("TMR_LOCAL_DDS_TEST") != "1", reason="local only")
def test_dds(tmp_path):
    source = turn.LocalTwist("turn")
    try:
        time.sleep(0.4)
        ws = session()
        assert play(ws, source, lambda: len(ws.out) < 3) == "RELEASE"
        assert ",l=500,r=-500," in ws.out[2]
    finally:
        source.close()


@pytest.fixture
def collect_tk_on_main_thread():
    yield
    # Destroyed test windows can remain in callback cycles. Reclaim them here
    # before a later socket worker can trigger Tcl_AsyncDelete on its thread.
    assert threading.current_thread() is threading.main_thread()
    gc.collect()


@pytest.mark.usefixtures("collect_tk_on_main_thread")
@pytest.mark.skipif(os.environ.get("TMR_TEST_XVFB") != "1", reason="virtual GUI only")
@pytest.mark.parametrize("event", ["<ButtonRelease-1>", "<FocusOut>", "<Leave>"])
@pytest.mark.parametrize("limit", [2, 5])
def test_ui(tmp_path, monkeypatch, event, limit):
    import tkinter as tk

    base = tk.Tk
    clicks = []

    class Screen(base):
        def __init__(self):
            super().__init__()

            def send(name):
                button = self.winfo_children()[1]
                button.event_generate(name)

            self.after(120, lambda: send("<ButtonPress-1>"))
            self.after(200, lambda: send(event))
            self.after(300, lambda: send("<ButtonPress-1>"))
            self.after(430, self.destroy)

    monkeypatch.setattr(tk, "Tk", Screen)

    def fake(folder, source, boots, held, display, *, seconds, drop_control):
        assert seconds == limit and not drop_control
        assert boots == (9, 81) and held()
        clicks.append(1)
        while held():
            time.sleep(0.004)
        clicks.append(0)
        return "RELEASE"

    write_status(tmp_path)
    turn.operator(tmp_path, None, fake, seconds=limit)
    assert clicks == [1, 0]


@pytest.mark.parametrize("seconds,stop", [(2, 41), (5, 100)])
def test_continuous_turn(monkeypatch, seconds, stop):
    ws = session()
    now = [0.0]
    monkeypatch.setattr(turn.time, "monotonic", lambda: now[0])
    recv = ws.recv

    def advance():
        now[0] += 0.02
        return recv()

    ws.recv = advance
    status, idle, _, _, link, ack, active, *_ = ws.queue
    end = ws.queue[-1]
    ws.queue = [status, dict(idle, k44=0), *ws.queue[1:4]]
    for q in range(2, stop):
        ws.queue.extend((active, dict(link, k44=100 + q), dict(ack, q=q)))
    ws.queue.extend(
        (
            status,
            dict(end, phase="LINK_STOP", reason="TIME_LIMIT"),
            dict(end, reason="TIME_LIMIT", accepted=stop-2, applied=stop-3),
        )
    )
    assert play(ws, seconds=seconds) == "TIME_LIMIT"
    assert len(ws.out) == stop and ws.out[1].endswith(turn.turn_plan(seconds))
    assert all(
        f"q={q},k={100 + q},sel=1,l=500,r=-500" in ws.out[q] for q in range(2, stop)
    )


def disconnect_session():
    ws = session()
    status, state = ws.queue[6:8]
    status.update(stm_t_ms=1400, left_cps=330, right_cps=-310)
    state.update(tick=1400, state="APPLIED", reason="NONE", k44=0,
                 left=150, right=-150, lc=330, rc=-310)
    # Repeated snapshots must not count as a second encoder tick.
    ws.queue[8:8] = [status.copy(), state.copy(), dict(status, stm_t_ms=1500),
                     dict(state, tick=1500)]
    ws.cuts = []
    ws.shutdown = lambda: ws.cuts.append(len(ws.queue))
    return ws


def test_drop_only_command_stream_after_motion(tmp_path, monkeypatch):
    ws = disconnect_session()
    connections = []

    def open_socket(*args, **kwargs):
        connections.append(args)
        return ws

    ws.close = lambda **kwargs: None
    monkeypatch.setattr(turn, "only_monitor", lambda: True)
    write_status(tmp_path)
    monkeypatch.setitem(sys.modules, "websocket", SimpleNamespace(create_connection=open_socket))
    result = turn.run(tmp_path, Samples(), (9, 81), lambda: True, lambda msg: None,
                      drop_control=True)
    assert result == "CONTROL_DROPPED" and ws.cuts == [4]
    assert len(connections) == 1 and connections[0][0].endswith("/ws/ros2")
    assert [s.split(",")[1] for s in ws.out[1:]] == ["DV1_RUN", "DV1_SET"]
    rows = list(map(json.loads, (tmp_path / "turn.jsonl").read_text().splitlines()))
    assert rows[0]["seconds"] == 2 and rows[0]["drop_control"]
    assert rows[-1]["control_dropped"] and rows[-1]["ticks"] == [1400, 1500]
    assert not any(r.get("done") for r in rows)


def test_drop_real_local_socket_sends_no_release():
    websocket = pytest.importorskip("websocket")
    ws = disconnect_session()
    client, peer = socket.socketpair()
    with client, peer:
        real = websocket.WebSocket()
        real.sock = client
        real.connected = True
        ws.shutdown = real.shutdown
        peer.settimeout(0.5)
        assert turn.execute(ws, (9, 81), Samples(), lambda: True, lambda **kw: None,
                            lambda msg: None, drop_control=True) == "CONTROL_DROPPED"
        assert peer.recv(1) == b""
        assert not any("RELEASE" in s for s in ws.out)


@pytest.mark.parametrize("updates", [
    dict(tick=1400), dict(tick=1600), dict(lc=0), dict(rc=15), dict(left=0),
    dict(right=-151), dict(applied=0), dict(goal=[0, 0]), dict(state="OUTPUT_OFF"),
    dict(reason="FAULT"), dict(phase="LINK_STOP"),
])
def test_drop_needs_matching_encoder_and_owner_view(updates):
    ws = disconnect_session()
    status, view = ws.queue[10:12]
    assert turn.moving_tick(status, view) == 1500
    assert turn.moving_tick(status, dict(view, **updates)) is None


@pytest.mark.parametrize("bad", [dict(owner=4), dict(session=4), dict(stm=82),
                                 dict(fresh=False), dict(accepted=2)])
def test_drop_guard_errors_still_request_release(bad):
    ws = disconnect_session()
    ws.queue[11].update(bad)
    with pytest.raises(ValueError):
        turn.execute(ws, (9, 81), Samples(), lambda: True, lambda **kw: None,
                     lambda msg: None, drop_control=True)
    assert not ws.cuts and "RELEASE" in ws.out[-1]


def test_button_up_wins_before_drop():
    ws = disconnect_session()
    assert turn.execute(ws, (9, 81), Samples(), lambda: len(ws.queue) > 4,
                        lambda **kw: None, lambda msg: None, drop_control=True) == "RELEASE"
    assert not ws.cuts and "RELEASE" in ws.out[-1]


def test_drop_does_not_accept_long_duration():
    ws = disconnect_session()
    with pytest.raises(ValueError, match="two seconds"):
        turn.execute(ws, (9, 81), Samples(), lambda: True, lambda **kw: None,
                     lambda msg: None, seconds=5, drop_control=True)
    assert not ws.out and not ws.cuts


@pytest.mark.usefixtures("collect_tk_on_main_thread")
@pytest.mark.skipif(os.environ.get("TMR_TEST_XVFB") != "1", reason="virtual GUI only")
def test_drop_ui_never_claims_stop(tmp_path, monkeypatch):
    import tkinter as tk
    base, results, calls = tk.Tk, [], []

    class Screen(base):
        def __init__(self):
            super().__init__()
            self.after(160, self.click)
            self.after(310, self.click)
            self.after(420, self.read_result)

        def click(self):
            self.winfo_children()[1].event_generate("<ButtonPress-1>")

        def read_result(self):
            results.append(self.winfo_children()[0].cget("text"))
            self.destroy()

    def fake(folder, source, boots, held, display, *, seconds, drop_control):
        calls.append((seconds, drop_control, held()))
        return "CONTROL_DROPPED"

    monkeypatch.setattr(tk, "Tk", Screen)
    write_status(tmp_path)
    turn.operator(tmp_path, None, fake, drop_control=True)
    assert calls == [(2, True, True)]
    assert results == ["제어 연결 끊김 · 정지 미확인"]
