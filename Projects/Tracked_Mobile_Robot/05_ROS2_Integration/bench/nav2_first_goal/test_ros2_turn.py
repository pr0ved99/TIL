"""Offline ROS adapter, interlock, and one-shot UI checks with no hardware endpoint."""

from datetime import datetime, timezone
import json
import os
import time

import pytest

import ros2_turn as turn
from test_ros2_zero import Loop


class Samples:
    def _exchange(self, yaw):
        return time.time_ns(), (0.0,) * 5 + (yaw,)


def session():
    ws = Loop()
    ws.queue[0]["pair41"]["drive"] = True
    ws.queue[6]["pair41"]["drive"] = True
    ws.queue[6].update(left_pwm=150, right_pwm=-150)
    for v in ws.queue:
        if v.get("kind") == "pv_state" and v.get("accepted"):
            v["goal"] = [500, -500]
    return ws


def play(ws, source=None, hold=lambda: True):
    return turn.execute(
        ws, (9, 81), source or Samples(), hold, lambda **kw: None, lambda s: None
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


def test_release():
    ws = session()
    assert play(ws, hold=lambda: len(ws.out) < 3) == "RELEASE"
    assert len(ws.out) == 4 and "RELEASE" in ws.out[-1]


def test_release_during_dds():
    ws = session()
    held = True

    class LetGo(Samples):
        def _exchange(self, yaw):
            nonlocal held
            held = not yaw
            return super()._exchange(yaw)

    with pytest.raises((ValueError, IndexError)):
        play(ws, LetGo(), lambda: held)
    assert not any("DV1_SET" in m for m in ws.out) and "RELEASE" in ws.out[-1]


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
                    dict(base, stm_t_ms=150 * i, local_time=t.isoformat(), last_seq=22)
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


@pytest.mark.skipif(os.environ.get("TMR_TEST_XVFB") != "1", reason="virtual GUI only")
@pytest.mark.parametrize("event", ["<ButtonRelease-1>", "<FocusOut>", "<Leave>"])
def test_ui(tmp_path, monkeypatch, event):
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

    def fake(folder, source, boots, held, display):
        assert boots == (9, 81) and held()
        clicks.append(1)
        while held():
            time.sleep(0.004)
        clicks.append(0)
        return "RELEASE"

    write_status(tmp_path)
    turn.operator(tmp_path, None, fake)
    assert clicks == [1, 0]


def test_continuous_turn(monkeypatch):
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
    for q in range(2, 41):
        ws.queue.extend((active, dict(link, k44=100 + q), dict(ack, q=q)))
    ws.queue.extend(
        (
            status,
            dict(end, phase="LINK_STOP", reason="TIME_LIMIT"),
            dict(end, reason="TIME_LIMIT", accepted=39, applied=38),
        )
    )
    assert play(ws) == "TIME_LIMIT"
    assert len(ws.out) == 41
    assert all(
        f"q={q},k={100 + q},sel=1,l=500,r=-500" in ws.out[q] for q in range(2, 41)
    )
