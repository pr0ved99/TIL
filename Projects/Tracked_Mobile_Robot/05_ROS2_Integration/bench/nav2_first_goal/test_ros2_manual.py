"""Drive the real Tk bindings in a virtual X server, with no robot connection."""
import gc
import json
import os
import threading
import time

import pytest

tk = pytest.importorskip("tkinter")

import ros2_manual as manual
from ros2_turn import Motion
from test_ros2_turn import Samples, write_status

pytestmark = pytest.mark.skipif(os.environ.get("TMR_TEST_XVFB") != "1", reason="virtual GUI only")


@pytest.fixture
def root():
    window = tk.Tk()
    errors = []
    window.report_callback_exception = lambda _, exc, tb: errors.append(exc)
    yield window
    try:
        window.destroy()
    except tk.TclError:
        pass
    gc.collect()
    assert not errors


def focus(root):
    root.update()
    root.focus_force()
    root.update()


def pump(root, done):
    end = time.monotonic() + 1
    while not done() and time.monotonic() < end:
        root.update()
        time.sleep(.002)
    assert done()


def live(root, folder, action=None, arm=True, only=None, seconds=2):
    steps = []

    def run(folder, source, boots, held, display, *, motion, seconds):
        assert boots == (9, 81)
        steps.append(motion)
        until = time.monotonic() + .9
        while held():
            if time.monotonic() > until:
                steps.append("stuck")
                return "TIME_LIMIT"
            time.sleep(.002)
        steps.append("up")
        return "RELEASE"

    write_status(folder)
    pad = manual.ManualPad(root, folder, Samples(), action=action or run, only=only,
                           seconds=seconds)
    focus(root)
    if arm:
        pad.arm.invoke()
        root.update()
        assert pad.enabled
    return pad, steps


@pytest.mark.parametrize("key,direction", [
    ("w", Motion.FORWARD), ("a", Motion.LEFT), ("s", Motion.REVERSE), ("d", Motion.RIGHT),
    ("Up", Motion.FORWARD), ("Left", Motion.LEFT), ("Down", Motion.REVERSE), ("Right", Motion.RIGHT),
])
def test_offline_keys(root, key, direction, monkeypatch):
    def fail(*args):
        pytest.fail("preview touched recording or hardware")
    monkeypatch.setattr(manual, "ready", fail)
    pad = manual.ManualPad(root, action=fail)
    focus(root)
    for _ in range(2):
        root.event_generate(f"<KeyPress-{key}>")
        root.update()
        assert pad.motion is direction and pad.worker is None
        assert tuple(int(v["text"]) for v in pad.values) == direction.goals
        root.event_generate(f"<KeyRelease-{key}>")
        root.update()
        assert pad.motion is None and tuple(v["text"] for v in pad.values) == ("0", "0")


@pytest.mark.parametrize("motion", list(Motion))
@pytest.mark.parametrize("event", ["<ButtonRelease-1>", "<Leave>", "<FocusOut>", "<Unmap>"])
def test_pointer_or_focus_end(root, tmp_path, motion, event):
    pad, steps = live(root, tmp_path)
    button = pad.buttons[motion]
    button.event_generate("<ButtonPress-1>")
    pump(root, lambda: len(steps) > 0)
    button.event_generate(event)
    pump(root, lambda: pad.finished)
    assert "RELEASE" in pad.status["text"]
    pad.arm.invoke()
    button.event_generate("<ButtonPress-1>")
    root.event_generate("<KeyPress-a>")
    root.update()
    assert steps == [motion, "up"] and pad.motion is None and not pad.enabled


@pytest.mark.parametrize("event", ["<KeyRelease-w>", "<KeyPress-a>", "<KeyPress-space>",
                                   "<KeyPress-Escape>", "<KeyPress-Shift_L>", "stop", "mouse"])
def test_stop_and_input_conflicts(root, tmp_path, event):
    pad, steps = live(root, tmp_path)
    root.event_generate("<KeyPress-w>")
    pump(root, lambda: len(steps) > 0)
    if event == "stop":
        pad.stop_button.event_generate("<ButtonPress-1>")
    elif event == "mouse":
        pad.buttons[Motion.REVERSE].event_generate("<ButtonPress-1>")
    else:
        root.event_generate(event)
    pump(root, lambda: pad.finished)
    assert steps == [Motion.FORWARD, "up"]
    assert pad.motion is None and not pad.enabled


def test_repeat_pair_keeps_single_hold_until_real_release(root, tmp_path):
    pad, steps = live(root, tmp_path)
    root.event_generate("<KeyPress-d>", time=20)
    pump(root, lambda: len(steps) > 0)
    root.event_generate("<KeyPress-d>", time=21)
    root.event_generate("<KeyRelease-d>", time=100)
    root.event_generate("<KeyPress-d>", time=100)
    root.update()
    assert pad.motion is Motion.RIGHT and steps == [Motion.RIGHT]
    root.event_generate("<KeyRelease-d>", time=120)
    pump(root, lambda: pad.finished)
    assert steps == [Motion.RIGHT, "up"]


def test_key_already_down_and_modifier_never_launch(root, tmp_path):
    pad, steps = live(root, tmp_path, arm=False)
    root.event_generate("<KeyPress-Left>")
    pad.arm.invoke()
    root.event_generate("<KeyPress-Left>")
    assert not pad.enabled and not steps and not pad.worker
    root.event_generate("<KeyRelease-Left>")
    root.update()
    pad.arm.invoke()
    root.event_generate("<Control-KeyPress-d>")
    root.event_generate("<KeyPress-d>")
    assert not pad.enabled and not pad.worker


def test_changed_board_disarms(root, tmp_path, monkeypatch):
    pad, steps = live(root, tmp_path)
    monkeypatch.setattr(manual, "ready", lambda folder: (9, 82))
    pump(root, lambda: pad.boots == (9, 82))
    root.event_generate("<KeyPress-d>")
    assert not pad.enabled and not steps


@pytest.mark.parametrize("event", ["stalled", "recorder", "deadline", "close"])
def test_worker_stops_without_heartbeat(root, tmp_path, event):
    pad, steps = live(root, tmp_path)
    root.event_generate("<KeyPress-Up>")
    pump(root, lambda: len(steps) > 0)
    if event == "close":
        pad.close()
    elif event == "recorder":
        (tmp_path / "rx.time").write_text("closed\n")
    elif event == "deadline":
        pad.started -= 4
    else:
        time.sleep(.18)
    pump(root, lambda: pad.finished)
    assert steps == [Motion.FORWARD, "up"]


def test_no_confirmation_on_failure(root, tmp_path):
    def fail(*args, **kwargs):
        raise TimeoutError("no STOPPED")
    pad, _ = live(root, tmp_path, fail)
    root.event_generate("<KeyPress-s>")
    pump(root, lambda: pad.finished)
    assert "정지 미확인" in pad.status["text"] and not pad.enabled


def test_start_timeout_keeps_stop_unconfirmed(root, tmp_path):
    def fail(*args, **kwargs):
        raise manual.BeginTimeout("begin_timeout")
    pad, _ = live(root, tmp_path, fail, only=Motion.RIGHT, seconds=5)
    root.event_generate("<KeyPress-d>")
    pump(root, lambda: pad.finished)
    assert "begin_timeout" in pad.status["text"] and "정지 미확인" in pad.status["text"]
    assert "S0 잠금" in pad.status["text"] and not pad.enabled


def test_preview_times_out_and_requires_key_up(root):
    pad = manual.ManualPad(root)
    focus(root)
    root.event_generate("<KeyPress-Up>")
    pad.started -= 3
    pump(root, lambda: pad.motion is None)
    root.event_generate("<KeyPress-Up>")
    assert pad.motion is None
    root.event_generate("<KeyRelease-Up>")
    root.update()
    root.event_generate("<KeyPress-Up>")
    assert pad.motion is Motion.FORWARD


@pytest.mark.parametrize("only", [None, Motion.LEFT, Motion.FORWARD, Motion.REVERSE])
def test_five_seconds_needs_right_only(root, only):
    with pytest.raises(ValueError, match="right turn only"):
        manual.ManualPad(root, only=only, seconds=5)


def test_five_second_preview(root):
    pad = manual.ManualPad(root, only=Motion.RIGHT, seconds=5)
    focus(root)
    root.event_generate("<KeyPress-d>")
    pad.started -= 4
    timer = pad.timer
    pump(root, lambda: pad.timer != timer)
    assert pad.motion is Motion.RIGHT and "최대 5초" in pad.limit["text"]
    pad.started -= 1
    pump(root, lambda: pad.motion is None)
    assert pad.worker is None


def test_five_second_hold_guard(root, tmp_path):
    pad, steps = live(root, tmp_path, only=Motion.RIGHT, seconds=5)
    root.event_generate("<KeyPress-d>")
    pump(root, lambda: len(steps) > 0)
    pad.started -= 4
    assert pad._held()
    pad.started -= 2.5
    pump(root, lambda: pad.finished)
    assert steps == [Motion.RIGHT, "up"]


@pytest.mark.parametrize("motion,key,seconds", [
    (Motion.FORWARD, "Up", 2), (Motion.REVERSE, "s", 2), (Motion.LEFT, "Left", 2),
    (Motion.RIGHT, "d", 2), (Motion.RIGHT, "d", 5),
])
def test_pad_to_log_releases_while_set_ack_pending(root, tmp_path, monkeypatch, motion, key, seconds):
    import websocket
    import ros2_turn
    from test_ros2_motion import motion_socket

    ws = motion_socket(*motion.goals)
    waiting, released = threading.Event(), threading.Event()
    recv, send = ws.recv, ws.send

    def delayed_recv():
        if ws.queue[0].get("q") == 2:
            waiting.set()
            assert released.wait(.4), "button up must not wait for SET acknowledgement"
        return recv()

    def collect(wire):
        send(wire)
        if wire.startswith("BV,RELEASE,"):
            released.set()

    ws.recv, ws.send = delayed_recv, collect
    ws.close = lambda timeout: None
    monkeypatch.setattr(ros2_turn, "only_monitor", lambda: True)
    monkeypatch.setattr(websocket, "create_connection", lambda *args, **kw: ws)
    pad, _ = live(root, tmp_path, manual.run, arm=False, seconds=seconds,
                  only=motion if seconds == 5 else None)
    for event in ["<Enter>", "<ButtonPress-1>", "<ButtonRelease-1>"]:
        pad.arm.event_generate(event, x=8, y=8)
    root.update()
    assert pad.enabled and not ws.out
    root.event_generate(f"<KeyPress-{key}>")
    pump(root, waiting.is_set)
    root.event_generate(f"<KeyRelease-{key}>")
    pump(root, lambda: pad.finished)
    assert "RELEASE" in pad.status["text"] and released.is_set()
    assert ws.out[0] == "HELLO" and [s.split(",")[1] for s in ws.out[1:]] == [
        "DV1_RUN", "DV1_SET", "RELEASE"]
    left, right = motion.goals
    assert f",l={left},r={right}," in ws.out[2]
    log = [json.loads(line) for line in (tmp_path / "turn.jsonl").read_text().splitlines()]
    assert log[0]["direction"] == motion.name and log[0]["seconds"] == seconds
    assert ws.out[1].endswith(",v=" + ros2_turn.turn_plan(seconds, motion))
    assert log[-1]["done"] and log[-1]["reason"] == "RELEASE"


def test_only_recognized_stop_results_can_confirm(root, tmp_path):
    pad, _ = live(root, tmp_path, lambda *a, **kw: "CONTROL_DROPPED")
    root.event_generate("<KeyPress-Left>")
    pump(root, lambda: pad.finished)
    assert "정지 미확인" in pad.status["text"] and not pad.enabled


def test_preview_modified_key_must_be_released_before_motion(root):
    pad = manual.ManualPad(root)
    focus(root)
    root.event_generate("<Control-KeyPress-w>")
    root.event_generate("<KeyPress-w>")
    assert pad.motion is None
    root.event_generate("<KeyRelease-w>")
    root.update()
    root.event_generate("<KeyPress-w>")
    assert pad.motion is Motion.FORWARD


@pytest.mark.parametrize("allowed", list(Motion))
@pytest.mark.parametrize("requested", list(Motion))
@pytest.mark.parametrize("keyboard", [True, False])
def test_single_direction_session(root, tmp_path, allowed, requested, keyboard):
    pad, steps = live(root, tmp_path, only=allowed)
    assert [m for m, button in pad.buttons.items() if button["cursor"] == "hand2"] == [allowed]
    key = manual.PAD[requested][1]
    if keyboard:
        root.event_generate(f"<KeyPress-{key}>")
    else:
        pad.buttons[requested].event_generate("<ButtonPress-1>")
    if requested is not allowed:
        assert not pad.worker and not steps and not pad.enabled and not pad.motion
        return
    pump(root, lambda: len(steps) > 0)
    root.event_generate(f"<KeyRelease-{key}>" if keyboard else "<ButtonRelease-1>")
    pump(root, lambda: pad.finished)
    assert steps == [allowed, "up"]


@pytest.mark.parametrize("key_up", [True, False])
def test_manual_stale_ticket_waits_for_fresh_pair_or_key_up(root, tmp_path, monkeypatch, key_up):
    """Use Tk key events, the real preflight file and one in-memory WS."""
    import websocket
    import ros2_turn
    from test_ros2_motion import motion_socket

    ws = motion_socket(500, -500)
    delayed, resume, started = threading.Event(), threading.Event(), threading.Event()
    current, idle = ws.queue[:2]
    # The last HTTP sample projects ESP uptime at about 9500 ms. First WS
    # status was generated earlier, when the age field still looked good.
    early = dict(current, uptime_ms=9420, pair41=dict(current["pair41"], ms=10200, age_ms=44))
    ws.queue[:2] = [early, dict(idle, k44=121), current, idle]
    recv, send = ws.recv, ws.send

    def receive():
        if ws.queue[0] is current:
            delayed.set()
            assert resume.wait(.45)
        if ws.queue[0].get("q") == 2:
            started.set()
            assert released.wait(.45)
        return recv()

    released = threading.Event()

    def collect(wire):
        send(wire)
        if wire.startswith("BV,RELEASE,"):
            released.set()

    ws.recv, ws.send, ws.close = receive, collect, lambda timeout: None
    monkeypatch.setattr(ros2_turn, "only_monitor", lambda: True)
    monkeypatch.setattr(websocket, "create_connection", lambda *args, **kw: ws)
    pad, _ = live(root, tmp_path, manual.run, only=Motion.RIGHT, seconds=5)
    root.event_generate("<KeyPress-d>")
    pump(root, delayed.is_set)
    assert ws.out == ["HELLO"]
    if key_up:
        root.event_generate("<KeyRelease-d>")
        pump(root, pad.stop.is_set)
    resume.set()
    if not key_up:
        pump(root, started.is_set)
        root.event_generate("<KeyRelease-d>")
    pump(root, lambda: pad.finished)
    assert not pad.enabled
    log = [json.loads(line) for line in (tmp_path / "turn.jsonl").read_text().splitlines()]
    assert [row["skipped_k44"] for row in log if "skipped_k44" in row] == [121]
    if key_up:
        assert ws.out == ["HELLO"] and not any("twist" in event for event in log)
        assert "시작 요청 미전송" in pad.status["text"] and "정지 미확인" in pad.status["text"]
    else:
        assert len(ws.out) == 4 and ",q=1,k=123," in ws.out[1]
        assert "DV1_SET" in ws.out[2] and "RELEASE" in ws.out[3]
        assert log[-1]["done"] and log[-1]["reason"] == "RELEASE"
