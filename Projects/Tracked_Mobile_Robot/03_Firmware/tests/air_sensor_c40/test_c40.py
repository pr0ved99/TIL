"""Offline tests. Existing C behavior and the proposed policy have separate oracles."""
import csv
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys

import pytest

from air_policy import Block, FIXTURES, Frame, MASK, OFF, REV, Ticket, Trial, View, full_window, vector

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
CORE = FW / "stm32_uart_mvp/Core"
sys.path.insert(0, str(HERE.parent / "sensor_drive_c38"))
import test_c38 as c38
from test_c38 import gate, stm

T = Ticket(11, 22, 33, 44, vector("L"))


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    root = tmp_path_factory.mktemp("c40")
    source = (CORE / "Src/motor_bench.inc").read_text()
    a = source.index("static duty_reason_t motor_bench_guard(")
    b = source.index("/* Do not start", a)
    (root / "guard.inc").write_text(source[a:b])
    subprocess.run([*c38.c25.FLAGS, "-I", root, "-I", CORE / "Inc", "-I", FW / "shared",
                    HERE / "guard_host.c", "-o", root / "guard"], check=True, timeout=20)

    def run(tag, fault="decode"):
        return subprocess.check_output([root / "guard", tag, fault], text=True, timeout=5).strip()
    return run


def good(ms=0, t=T, **changes):
    block = Block((ms // 100 + 2) & MASK, (ms - ms % 100) & MASK, "BOTH_HIGH", True)
    view = View(t, block, REV, REV, "READY", True, True, esp_high=True, estop=False, still=True)
    return replace(view, **changes)


def select(view, t=T, now=0, last=43):
    run = Trial(t, last)
    assert run.cycle(now, view, Frame(t, "SELECT", 1)) == OFF
    return run


def replay(until, t=T, start=0):
    """10 ms polls, a KEEP every 100 ms and distinct encoder/output feedback."""
    run = Trial(t, t.trial - 1)
    for dt in range(0, until + 1, 10):
        ms = start + dt
        op = {0: "SELECT", 10: "ARM", 20: "ZERO", 30: "START", 5640: "QUIET_ACK"}.get(dt)
        if dt and dt % 100 == 0:
            op = "KEEP"
        frame = Frame(t, op, run.seq + 1) if op else None
        v = good(ms, t, disarmed=dt <= 10, applied=run.output, still=not 430 < dt <= 5430)
        after = ((ms & MASK), replace(v, applied=FIXTURES[t.tag])) if dt == 430 else None
        out = run.cycle(ms & MASK, v, frame, after_write=after)
        assert run.first_fault is None
        assert out == (FIXTURES[t.tag] if 430 <= dt < 5430 else OFF)
    return run


@pytest.mark.parametrize("side", ["L", "R"])
@pytest.mark.parametrize("start", [0, (MASK // 100)*100 - 500])
def test_only_one_output_and_no_restart(probe, side, start):
    t = replace(T, tag=vector(side))
    assert probe(t.tag) == f"{1 if side == 'L' else 2} 90 5 0 1 0 F"
    run = replay(5830, t, start)
    assert run.phase == "DONE" and run.echoed
    assert run.on == (start+430) & MASK and run.off == (start+5430) & MASK
    assert run.cycle((start+5840) & MASK, good(start+5840, t), Frame(t, "START", 100)) == OFF
    assert run.phase == "DONE"
    assert select(good(0, t), t, last=t.trial).phase == "ABORT"


def test_esp_selection_and_candidate_low_voltage_veto(gate):
    stream = "@0\n" + c38.STOPPED + "\n" + c38.LOW + "\n@100\n"
    _, decision = c38.c25.invoke(gate, stream, "READY", c38.AIR).splitlines()
    assert decision == ("IDLE" if c38.SENSOR_ONLY else "SELECT")
    assert c38.AIR.endswith(T.tag)
    assert select(good(esp_high=False)).first_fault[-1] == "esp_k1"


def test_observed_c39_with_other_conditions_forced_good():
    data = c38.c25.DATA / "sensor_link_c39"
    with (data / "sensors.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 748
    for r in rows:
        ms = int(r["board_ms"])
        b = Block(int(r["seq"]), ms, r["state"], True)
        assert select(good(ms, block=b), now=ms).first_fault[-1] == "k1"
    ready = [s for s in map(json.loads, (data / "status.jsonl").read_text().splitlines())
             if "startup_reason" in s]
    assert len(ready) == 410
    for r in ready:
        assert r["startup_state"] == "READY" and r["reason"] == "ESTOP_ACTIVE"
        v = good(startup=r["startup_state"], esp_high=r["k1"]["state"] == "BOTH_HIGH")
        assert v.esp_veto(T) == "esp_k1"
        assert select(replace(v, estop=True)).first_fault[-1] == "estop"


def test_real_stm_k1_transition(stm):
    pairs = [(215000, 215000)] * 2 + [(215000, 211000), (215000, 215000),
                                      (212000, 212000), (212000, 212000), (290000, 290000)]
    samples = [f"{i} {100*i} {u} 150800 {d}" for i, (u, d) in enumerate(pairs, 1)]
    lines = c38.c25.invoke(stm, "0\n" + "\n".join(samples) + "\n").splitlines()
    results = []
    for ms, line in enumerate(lines, 1):
        r = dict(field.split("=") for field in line.split(",")[1:])
        b = Block(int(r["seq"]), ms*100, r["state"], r["valid"] == "1")
        results.append(select(good(ms*100, block=b), now=ms*100).phase)
    assert results == ["ABORT", "SELECTED", "ABORT", "ABORT", "ABORT", "SELECTED", "ABORT"]


@pytest.mark.parametrize("spec", [
    "MXUBF0900501", "MXULR0900501", "MXURC0900531", "MXPLF4000501",
    "MXULF1200501", "MXURF0906001", "MXULF0890501", "MXULF0900502", "MXURF1210501",
    "GROUND", "CMD", "", T.tag + "x", T.tag[:-1], T.tag[:-1] + "0",
])
def test_scope(probe, spec):
    tag = spec
    if len(spec) == 12:
        tag += f"{sum(i*ord(c) for i, c in enumerate(spec, 1))%97:02}"
        assert (probe(tag) != "INVALID") == (spec not in {"MXULF0900502", "MXURF1210501"})
    t = replace(T, tag=tag)
    assert select(good(t=t), t).first_fault[-1] == "scope"


@pytest.mark.parametrize("side", ["L", "R"])
@pytest.mark.parametrize("case,reason", [
    ("normal", "OK"), ("gap20", "OK"), ("gap21", "POLL_GAP"), ("arm", "PERMISSION"),
    ("permit", "PERMISSION"), ("clock", "SAMPLE"), ("old", "SAMPLE"), ("invalid", "SAMPLE"),
    ("pwm", "OUTPUT"), ("opposite", "IDLE_MOVED"), ("reverse", "REVERSE"),
    ("speed", "GROUND_SPEED"), ("distance", "GROUND_DISTANCE"),
    ("stall", "STOPPED"), ("start", "NO_START"),
])
def test_actual_guard_during_hold(probe, side, case, reason):
    t = replace(T, tag=vector(side))
    observed = probe(t.tag, case)
    assert observed == "DUTY_" + reason
    run = replay(450, t)
    view = good(460, t, disarmed=False, applied=run.output,
                guard_fault="" if observed == "DUTY_OK" else observed)
    out = run.cycle(460, view)
    if reason == "OK":
        assert out == FIXTURES[t.tag]
    else:
        assert out == OFF and run.first_fault == ("RUN", 460, observed)


def change_fault(view, name):
    if name in ("esp_boot", "stm_boot", "owner", "trial", "tag"):
        value = vector("R") if name == "tag" else getattr(T, name) + 1
        return replace(view, echo=replace(T, **{name: value}))
    if name.startswith("adc_"):
        b = view.block
        change = {"adc_skip": dict(seq=b.seq+2, ms=b.ms+100),
                  "adc_back": dict(seq=b.seq-1, ms=b.ms-100),
                  "adc_retime": dict(ms=b.ms+1),
                  "adc_dt": dict(seq=b.seq+1, ms=b.ms+99),
                  "adc_invalid": dict(valid=False)}
        return replace(view, block=replace(b, **change[name]))
    if name.isupper():
        return replace(view, block=replace(view.block, state=name))
    values = dict(esp_mode="C25", stm_mode="SENSOR", startup="FAILED", key=False,
                  air_confirmed=False, estop=True, queue_age=50, tel_age=250, owner_age=200,
                  k1_age=300, k1_skew=-300, ack_age=150, esp_high=False, comm_fault=True,
                  usb_lost=True, dma_stopped=True, pending_dma=True, sensor_fault=True)
    return replace(view, **{name: values[name]})


@pytest.mark.parametrize("fault,reason", [
    ("esp_mode", "agreement"), ("stm_mode", "agreement"), ("tag", "agreement"),
    ("esp_boot", "agreement"), ("stm_boot", "agreement"), ("trial", "agreement"),
    ("owner", "agreement"), ("key", "operator"), ("startup", "operator"),
    ("air_confirmed", "operator"), ("queue_age", "link_age"), ("tel_age", "link_age"),
    ("owner_age", "link_age"), ("ack_age", "link_age"), ("estop", "estop"),
    ("k1_age", "esp_k1"), ("k1_skew", "esp_k1"), ("esp_high", "esp_k1"),
    ("comm_fault", "transport"), ("usb_lost", "transport"), ("dma_stopped", "capture"),
    ("pending_dma", "capture"), ("sensor_fault", "capture"), ("adc_invalid", "k1"),
    *[(s, "k1") for s in ("PENDING", "BOTH_LOW", "J7_ONLY", "UNRESOLVED",
                           "REVIEW", "INVALID", "OUT_OF_RANGE", "STALE", "UNKNOWN")],
])
def test_fault_at_every_stage(fault, reason):
    # Fault before every command, at both sides of the single write, during hold and coast.
    for ms, op in [(0, "SELECT"), (10, "ARM"), (20, "ZERO"), (30, "START"), (100, "KEEP"),
                   (430, None), (430, "post"), (450, None), (500, "KEEP"), (5450, None)]:
        r = replay(ms-10)
        v = good(ms, disarmed=ms <= 10, applied=r.output)
        if op == "post":
            out = r.cycle(ms, v, after_write=(ms, change_fault(replace(v, applied=(90, 0)), fault)))
        else:
            cmd = Frame(T, op, r.seq+1) if op else None
            out = r.cycle(ms, change_fault(v, fault), cmd)
        assert r.phase == "ABORT" and out == OFF
        first = r.first_fault
        assert first[1:] == (ms, reason)
        for late in ("KEEP", "START", "SELECT", "DISARM"):
            assert r.cycle(ms+10, good(ms+10), Frame(T, late, 100)) == OFF
            assert r.phase == "ABORT" and r.first_fault == first


@pytest.mark.parametrize("name", ["adc_skip", "adc_back", "adc_retime", "adc_dt"])
def test_sequence_gap_or_reused_timestamp(name):
    r = replay(490)
    v = change_fault(good(490, disarmed=False, applied=r.output), name)
    assert r.cycle(500, v) == OFF and r.first_fault[-1] == "adc_gap"


def test_wrap_and_boundaries():
    old = Block(MASK, MASK-49, "BOTH_HIGH", True)
    current = Block(0, 50, "BOTH_HIGH", True)
    assert current.fault(349, old) is None
    assert current.fault(350, old) == "adc_age"
    assert current.fault(49, old) == "adc_age"
    assert good(owner_age=199, tel_age=249, k1_age=299, k1_skew=299,
                ack_age=149, queue_age=49).esp_veto(T) is None
    for key in ("esp_boot", "stm_boot", "owner", "trial"):
        t = replace(T, **{key: 0})
        assert select(good(t=t), t, last=0).phase == "ABORT"
    assert select(View(T, good().block)).phase == "ABORT"


@pytest.mark.parametrize("delta,permitted", [(19, True), (20, True), (21, False)])
def test_poll_gap(delta, permitted):
    r = replay(450)
    v = good(450+delta, applied=r.output, disarmed=False)
    r.cycle(450+delta, v)
    assert (r.output != OFF) == permitted


@pytest.mark.parametrize("age,permitted", [(299, True), (300, False)])
def test_expiry_beats_keep_and_ping_does_not_renew(age, permitted):
    r = replay(500)
    for ms in range(510, 800, 10):
        v = good(ms, disarmed=False, applied=r.output)
        assert r.cycle(ms, v, Frame(T, "PING", 99)) == (90, 0)
    v = good(500+age, disarmed=False, applied=r.output)
    r.cycle(500+age, v, Frame(T, "KEEP", r.seq+1))
    assert (r.output != OFF) == permitted
    if not permitted:
        assert r.first_fault[-1] == "lease"


@pytest.mark.parametrize("age,permitted", [(219, True), (220, False)])
def test_first_write_keeps_shorter_deadline(age, permitted):
    r = replay(200)
    last = 430-age
    r.cycle(last, good(last, disarmed=False), Frame(T, "KEEP", r.seq+1))
    for ms in range(220, 430, 10):
        assert r.cycle(ms, good(ms, disarmed=False)) == OFF
    v = good(430, disarmed=False)
    r.cycle(430, v, after_write=(430, replace(v, applied=(90, 0))))
    assert (r.output != OFF) == permitted
    if not permitted:
        assert r.first_fault[-1] == "first_keep"


@pytest.mark.parametrize("cmd,reason", [
    (Frame(T, "KEEP", 8), "replay"), (Frame(T, "KEEP", 10), "replay"),
    (Frame(replace(T, owner=100), "KEEP", 9), "replay"),
    (Frame(replace(T, trial=40), "DISARM", 1), "disarm"),
    (Frame(T, "ARM", 9), "command"), (Frame(T, "CMD", 9), "command"),
    (Frame(T, "START", 9), "command"), (Frame(T, "QUIET_ACK", 9), "command"),
])
def test_interleaved_frames(cmd, reason):
    r = replay(450)
    assert r.cycle(460, good(460, applied=r.output, disarmed=False), cmd) == OFF
    assert r.first_fault[-1] == reason


def test_write_requires_feedback_and_same_block():
    v = good(430, disarmed=False)
    for after, reason in [(None, "no_readback"), ((430, v), "output"),
                          ((451, replace(v, applied=(90, 0))), "poll")]:
        r = replay(420)
        assert r.cycle(430, v, after_write=after) == OFF
        assert r.first_fault == ("RUN", 430 if after is None else after[0], reason)
    r = replay(420, start=69)
    assert r.cycle(499, good(499, disarmed=False),
                   after_write=(500, good(500, applied=(90, 0), disarmed=False))) == OFF
    assert r.first_fault[-1] == "adc_race"


def test_stillness_and_post_stop_confirmation():
    assert select(good(still=False)).first_fault[-1] == "moving"
    r = replay(5630)
    assert r.quiet and r.output == OFF
    r.cycle(5640, good(5640, still=False, disarmed=False))
    assert r.first_fault[-1] == "moved_after_quiet"
    for moving, until, why in [(False, 5830, "unconfirmed"), (True, 7030, "coast")]:
        r = replay(5430)
        for ms in range(5440, until+1, 10):
            cmd = Frame(T, "KEEP", r.seq+1) if ms % 100 == 0 else None
            assert r.cycle(ms, good(ms, still=not moving, disarmed=False), cmd) == OFF
        assert r.first_fault == ("STOP", until, why)


def test_partial_adc_windows_not_attributed_to_running_motor():
    r = replay(5830)
    assert [i for i in range(100, 6001, 100) if full_window(r.on, r.off, i, 100)] == list(range(600, 5401, 100))
    assert [i for i in range(1000, 6001, 1000) if full_window(r.on, r.off, i, 1000)] == [2000, 3000, 4000, 5000]
    assert full_window(MASK-99, 50, 0, 100)
    assert not full_window(None, 50, 0, 100)
    assert not full_window(1000, 500, 400, 100)


def test_no_owner_or_default_mode_cannot_start():
    assert select(good(esp_mode="SENSOR", stm_mode="SENSOR")).phase == "ABORT"
    for first in (0, MASK-4094, MASK):
        r = Trial(T, 43)
        assert r.cycle(0, good(), Frame(T, "SELECT", first)) == OFF
        assert r.first_fault[-1] == "replay"
    r = Trial(T, 43)
    r.cycle(0, good(), Frame(T, "SELECT", MASK-4095))
    assert r.phase == "SELECTED"


def test_lost_disarm_keeps_local_watchdog():
    # ESP has withdrawn the owner's lease. No stop command reaches STM,
    # so STM sees nominal local inputs but never receives another KEEP.
    r = replay(500)
    assert good(500, key=False).esp_veto(T) == "operator"
    for ms in range(510, 801, 10):
        out = r.cycle(ms, good(ms, disarmed=False, applied=r.output))
        assert out == ((90, 0) if ms < 800 else OFF)
    assert r.first_fault == ("RUN", 800, "lease")


def test_frozen_adc_during_run_keep_is_not_a_sensor_refresh():
    r = replay(500)
    block = r.last_block
    for ms in range(510, 801, 10):
        v = good(ms, disarmed=False, applied=r.output, block=block)
        cmd = Frame(T, "KEEP", r.seq+1) if ms % 100 == 0 else None
        out = r.cycle(ms, v, cmd)
        assert out == ((90, 0) if ms < 800 else OFF)
    assert r.first_fault == ("RUN", 800, "adc_age")


def test_close_at_duration_despite_keep_and_late_echo_refused():
    r = replay(5420)
    v = good(5430, disarmed=False, applied=r.output)
    assert r.cycle(5430, v, Frame(T, "KEEP", r.seq+1)) == OFF
    assert r.off == 5430 and r.phase == "STOP"
    r = replay(5630)
    for ms in range(5640, 5830, 10):
        cmd = Frame(T, "KEEP", r.seq+1) if ms % 100 == 0 else None
        r.cycle(ms, good(ms, disarmed=False), cmd)
    assert r.cycle(5830, good(5830, disarmed=False), Frame(T, "QUIET_ACK", r.seq+1)) == OFF
    assert r.phase == "ABORT"


@pytest.fixture(scope="module")
def stop_host(gate):
    root = gate.parent
    source = (root / "gate.c").read_text()
    (root / "esp_core.inc").write_text(source[:source.index("#define main read_c25")])
    pc = c38.c25.pc
    subprocess.run([*c38.c25.FLAGS, "-Wno-unused-function", "-I", root,
                    "-I", pc.ESP.parent, "-I", c38.c25.HERE, HERE / "stop_host.c",
                    *sorted(pc.ESP.parent.glob("wifi_control_*.c")), "-o", root / "stop"],
                   check=True, timeout=25)
    return root / "stop"


@pytest.mark.parametrize("case,expected", [
    ("normal", "pass"), ("aborted", "aborted"), ("timeout", "unconfirmed"),
    *[(f, "waiting") for f in ("before_ack", "moving", "opposite", "late", "seq",
                                "encoder", "uart", "speed")],
])
def test_existing_esp_stop_confirmation(stop_host, case, expected):
    result = subprocess.check_output([stop_host, case], text=True, timeout=5)
    assert result.strip() == expected


def test_ping_does_not_select():
    r = Trial(T, 43)
    assert r.cycle(0, good(), Frame(T, "PING", 1)) == OFF
    assert r.phase == "IDLE" and r.renewed is None
