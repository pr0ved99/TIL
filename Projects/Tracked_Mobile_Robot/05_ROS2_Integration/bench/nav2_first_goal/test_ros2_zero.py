"""No network to the robot. Test the zero-only operator with an in-memory socket."""

from datetime import datetime, timezone
import json
import os
import time

import pytest

from ros2_zero import LocalZero, ZERO, browser_ready, execute, recording_active, seconds_left


class Loop:
    def __init__(self):
        self.out = []
        status = dict(
            source="STM_UART",
            boot_id=9,
            pair41=dict(stm=81, state="MATCH", mode="TRK183"),
            startup_state="READY",
            stm_connected=True,
            stm_stale=False,
            stm_age_ms=10,
            encoder_valid=True,
            state="DISARMED",
            encoder_arm_valid=False,
            left_pwm=0,
            right_pwm=0,
            left_cps=0,
            right_cps=0,
            k1=dict(state="BOTH_HIGH", j7_uv=12400000, j8_uv=12400000, valid=True, age_ms=10),
        )
        idle = dict(
            kind="pv_state",
            boot=9,
            stm=81,
            session=3,
            owner=0,
            phase="WAIT",
            left=0,
            right=0,
            lc=0,
            rc=0,
            fresh=True,
            drive=True,
            dv1=True,
            k44=123,
        )
        live = dict(
            idle,
            source="ros2",
            owner=3,
            control=2,
            sel=1,
            goal=[0, 0],
            phase="LINK",
            accepted=0,
            applied=0,
        )
        ack = dict(kind="pv_ack", boot=9, session=3, accepted=True)
        applied = dict(live, accepted=1, applied=1)
        self.queue = [
            status,
            idle,
            dict(ack, q=1),
            dict(live, phase="OPENING", k44=0),
            live,
            dict(ack, q=2),
            dict(status, state="ARMED", encoder_arm_valid=True),
            applied,
            dict(ack, q=3),
            dict(applied, phase="LINK_STOP", k44=0),
            status,
            dict(
                applied, phase="LINK_OK", state="STOPPED", k44=0, reason="RELEASE", still=[3300, 3400]
            ),
        ]

    def recv(self):
        return json.dumps(self.queue.pop(0))

    def send(self, msg):
        self.out.append(msg)


class Zero:
    def sample(self):
        return time.time_ns(), ZERO


def test_execute_zero(tmp_path):
    ws = Loop()
    execute(tmp_path, Zero(), ((9, 81), 1, 1), ws)
    assert len(ws.out) == 4 and ws.out[0] == "HELLO"
    assert ",l=0,r=0," in ws.out[2] and ws.out[-1].startswith("BV,RELEASE,")
    assert json.loads((tmp_path / "zero.jsonl").read_text().splitlines()[-1])["done"]


def test_zero_wait_crosses_run(tmp_path):
    ws = Loop()
    ws.queue[2:2] = [ws.queue[0], dict(ws.queue[1], sel=0, k44=0, wait44=True)]
    execute(tmp_path, Zero(), ((9, 81), 1, 1), ws)
    assert len(ws.out) == 4 and ",l=0,r=0," in ws.out[2]
    assert ws.out[1].startswith("BV,DV1_RUN,") and ws.out[3].startswith("BV,RELEASE,")


@pytest.mark.parametrize(
    "change", [dict(left_cps=1), dict(boot_id=7), dict(state="FAULT"), dict(stm_stale=True)]
)
def test_bad_start(tmp_path, change):
    ws = Loop()
    ws.queue[0].update(change)
    with pytest.raises(ValueError):
        execute(tmp_path, Zero(), ((9, 81), 1, 1), ws)
    assert ws.out == ["HELLO"]


def test_no_stale_release_proof(tmp_path):
    ws = Loop()
    ws.queue[-1]["still"] = [100, 100]
    with pytest.raises(ValueError):
        execute(tmp_path, Zero(), ((9, 81), 1, 1), ws)
    assert len(ws.out) == 4 and '"done":true' not in (tmp_path / "zero.jsonl").read_text()


@pytest.mark.skipif(os.environ.get("TMR_LOCAL_DDS_TEST") != "1", reason="explicit local DDS test only")
def test_local_dds(tmp_path):
    require_local = os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") == "LOCALHOST"
    assert require_local
    source = LocalZero()
    try:
        time.sleep(0.35)
        ws = Loop()
        execute(tmp_path, source, ((9, 81), 1, 1), ws)
        assert len(ws.out) == 4 and ",l=0,r=0," in ws.out[2]
        print(ws.out)
    finally:
        source.close()


def record_idle(folder, elapsed_ms, **changes):
    """Supply current status and USB indications for a completed browser run."""
    feedback = dict(
        owner="browser",
        control=1,
        state="STOPPED",
        end_reason="TIME_LIMIT",
        accepted_seq=41,
        applied_seq=40,
        tx=550,
    )
    trial = dict(
        esp_boot=9,
        stm_boot=81,
        dv1_begin=dict(
            owner="browser",
            control=1,
            wire=",G,I,150,180,100,200,150,150,180,100,200,150,250,02,AUT,AUT,",
        ),
        stm_result=dict(
            gd_reason="time",
            gd_on=61236,
            gd_off=63236,
            gd_updates=17,
            gd_last_l_count=886,
            gd_last_r_count=-788,
        ),
        dv1_feedback=feedback,
        dv1_set=dict(targets=[500, -500]),
        dv1_ws_set=dict(ws_session=1),
    )
    (folder / "trial-one.json").write_text(json.dumps(trial))
    raw = folder / "raw.bin"
    raw.touch()
    # Use the monitor's millisecond precision. Rounding up the filesystem
    # timestamp to microseconds could put the newest sample in the future.
    now = raw.stat().st_mtime
    rows = []
    for offset in (-200, -100, 0):
        x = dict(
            Loop().queue[0],
            last_seq=550,
            left_count="877",
            right_count="-778",
            local_time=datetime.fromtimestamp(now + offset / 1000, timezone.utc).isoformat(
                timespec="milliseconds"
            ),
            stm_t_ms=63236 + elapsed_ms + offset,
        )
        if not offset:
            x.update(changes)
        rows.append(json.dumps(x))
    (folder / "status.jsonl").write_text("\n".join(rows) + "\n")
    return now + 0.01


def test_wait_follows_capture_past_260_seconds(tmp_path):
    now = record_idle(tmp_path, 6998)
    timing = tmp_path / "rx.time"
    assert not recording_active(tmp_path, now)
    opened = datetime.fromtimestamp(now - 276, timezone.utc).isoformat()
    stamp = datetime.fromtimestamp(now, timezone.utc).isoformat()
    timing.write_text(f"opened {opened}\n{stamp} 15001\n")
    os.utime(timing, (now, now))
    assert recording_active(tmp_path, now + 0.01)
    assert browser_ready(tmp_path, now + 0.01) == ((9, 81), 1, 1)
    assert not recording_active(tmp_path, now + 3.1)
    with timing.open("a") as f:
        f.write(f"closed {stamp}\n")
    os.utime(timing, (now, now))
    assert not recording_active(tmp_path, now + 0.01)


@pytest.mark.parametrize("data", ["", "invalid\n", "opened t\n" + "t 1\n" * 100 + "closed t\n"])
def test_no_offer_from_missing_or_finished_recorder(tmp_path, data):
    timing = tmp_path / "rx.time"
    timing.write_text(data)
    assert not recording_active(tmp_path, timing.stat().st_mtime)


def test_five_seconds_from_display(tmp_path):
    # 02:45:06.809 KST. The most recent board sample was 6998 ms past PWM off.
    expected = ((9, 81), 1, 1)
    assert browser_ready(tmp_path, record_idle(tmp_path, 6998)) == expected
    for delay in range(5):
        assert seconds_left(10, 10 + delay) == 5 - delay
    now = record_idle(tmp_path, 11998)
    with pytest.raises(ValueError, match="outside handoff window"):
        browser_ready(tmp_path, now)  # no new offer this late
    assert browser_ready(tmp_path, now, offered=True) == expected
    assert seconds_left(10, 14.999) == 1
    with pytest.raises(ValueError, match="expired"):
        seconds_left(10, 15)
    with pytest.raises(ValueError, match="outside handoff window"):
        browser_ready(tmp_path, record_idle(tmp_path, 14001), offered=True)


@pytest.mark.parametrize(
    "change",
    [
        dict(boot_id=11),
        dict(stm_stale=True),
        dict(right_count="-777"),
        dict(last_seq=551),
        dict(left_pwm=1),
        dict(state="ARMED"),
    ],
)
def test_offer_keeps_rechecking(tmp_path, change):
    now = record_idle(tmp_path, 10500, **change)
    with pytest.raises(ValueError):
        browser_ready(tmp_path, now, offered=True)
