"""Offline check of the two PI runs and the single ROS 2 zero handoff."""

from datetime import datetime
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "04_PC_Serial_Control/tools"))
sys.path.insert(0, str(ROOT / "05_ROS2_Integration/bench/nav2_first_goal"))
from monitor_c46 import replay, track183  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402
from ros2_zero import ZeroOnly, check_status  # noqa: E402


def locked(r):
    return (
        r["pair41"]["state"] == "MATCH"
        and r["reason"] == "ESTOP_ACTIVE"
        and r["k1"]["state"] == "BOTH_LOW"
        and not any(r[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    )


def read(z, tmp, name):
    for f in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract(f"{name}/{f}", tmp)
    folder = tmp / name
    usb, mon = replay(folder)
    status = [json.loads(x) for x in z.open(name + "/status.jsonl")]
    h, problems = History(), []
    for line in z.open(name + "/wire.jsonl"):
        before = h.errors
        consume(h, json.loads(line))
        if h.errors != before:
            problems.append(h.problem)
    assert mon.issues == 1
    if name == "drive":
        assert mon.problem == "trailing partial USB record"
        assert problems == ["#18336 X,crc", "#8545 X,rx"]
        assert h.missing - h.before_start == 61
        assert all(map(locked, status[:100]))
        assert any(locked(r) and r["boot_id"] == 3789428186 for r in status)
    else:
        assert mon.problem == "missing CURRENT_ADC"
        assert not problems and h.missing == h.before_start
        assert all(map(locked, status[-100:])) and usb[-1]["k1"] == "BOTH_LOW"
    print(
        name,
        "USB/status/TEL",
        len(usb),
        len(status),
        len(h.rows),
        mon.problem,
        problems,
    )
    raw = (folder / "raw.bin").read_bytes().splitlines(keepends=True)
    results = [track183(line) for line in raw if line.startswith(b"TRK183,")]
    assert results == [trial["stm_result"] for trial in h.trials.values()]
    for key, t in h.trials.items():
        assert t == json.loads(z.read(f"{name}/trial-{key}.json")) and not t["wifi_gap"]
    return list(h.trials.values()), h.rows


def tel(rows, t, start, end):
    selected = [
        r
        for r in rows
        if (r["esp_boot"], r["stm_boot"]) == (t["esp_boot"], t["stm_boot"])
        and start <= r["tel_ms"] <= end
    ]
    assert selected and all(
        r["k1"] == "BOTH_HIGH"
        and r["encoder_valid"]
        and not (r["err"] or r["drop"] or r["wifi_gap"])
        for r in selected
    )
    return selected


def stationary(rows):
    assert not any(
        r[k]
        for r in rows
        for k in ("left_pwm_permille", "right_pwm_permille", "left_cps", "right_cps")
    )
    assert len({(r["left_count"], r["right_count"]) for r in rows}) == 1


def browser(t, rows):
    begin, end, fb = t["dv1_begin"], t["stm_result"], t["dv1_feedback"]
    assert (
        begin["owner"] == fb["owner"] == "browser"
        and begin["control"] == fb["control"] == 1
    )
    assert (
        ",G,I,150,180,100,200,150,150,180,100,200,150,250,02,AUT,AUT," in begin["wire"]
    )
    assert (
        end["gd_reason"] == "time"
        and end["gd_off"] - end["gd_on"] == 2000
        and end["gd_updates"] == 17
    )
    assert end["gd_last_l_count"] > 0 > end["gd_last_r_count"]
    assert (fb["state"], fb["end_reason"]) == ("STOPPED", "TIME_LIMIT")
    sent = [e for e in t["events"] if e.get("dv1") == "SET"]
    assert all(
        e["targets"] == [500, -500] and e["target_seq"] == n
        for n, e in enumerate(sent, 1)
    )
    ack = [e["accepted_seq"] for e in t["events"] if e.get("kind") == "A"]
    assert ack == list(range(fb["accepted_seq"] + 1))
    ms = [e["esp_rx_ms"] for e in sent]
    r = tel(rows, t, end["gd_on"], end["gd_off"] + 600)
    assert len(r) == 26 and all(
        x["left_pwm_permille"] > 0 > x["right_pwm_permille"] for x in r[:20]
    )
    assert all(x["state"] == "DISARMED" for x in r[20:])
    stationary(r[-2:])
    assert r[-1]["tel_ms"] - r[-2]["tel_ms"] == 100
    print(
        t["base"],
        "sent/accepted/applied",
        len(sent),
        fb["accepted_seq"],
        fb["applied_seq"],
        "14->15/max ms",
        ms[14] - ms[13],
        max(y - x for x, y in zip(ms, ms[1:])),
        "stopped",
        [v["tel_ms"] for v in r[-2:]],
    )


def handoff(z, b, t, rows):
    boots = b["esp_boot"], b["stm_boot"]
    assert boots == (t["esp_boot"], t["stm_boot"]) == (3789428186, 3831346202)
    assert b["events"][-1]["stream_id"] < t["events"][0]["stream_id"]
    assert (b["dv1_ws_set"]["ws_session"], t["dv1_ws_set"]["ws_session"]) == (1, 2)
    assert all(
        e["owner"] == "ros2" and e["control"] == 2 for e in t["events"] if "dv1" in e
    )
    (one,) = [e for e in t["events"] if e.get("dv1") == "SET"]
    assert one["target_seq"] == 1 and one["targets"] == [0, 0]
    fb = t["dv1_feedback"]
    assert fb["accepted_seq"] == fb["applied_seq"] == 1
    assert (fb["state"], fb["end_reason"]) == ("STOPPED", "RELEASE")
    assert t["stm_result"]["gd_reason"] == "dv_end" and t["stm_result"]["gd_on"] == 0
    held = tel(rows, t, 73435, 80436)
    assert len(held) == 71 and [r["tel_ms"] for r in held if r["state"] == "ARMED"] == [
        80236
    ]
    stationary(held)
    assert [r["tel_ms"] for r in held[-2:]] == [80336, 80436]
    assert all(
        r["state"] == "DISARMED" and r["last_seq"] == fb["tx"] for r in held[-2:]
    )

    # Replay only the adapter state machine. No ROS node, clock, socket or UI.
    trace = [json.loads(x) for x in z.open("drive/zero.jsonl")]
    session = ZeroOnly(boots, 1, 1)
    emitted = ["HELLO"]
    for i, line in enumerate(trace):
        x = line.get("received")
        if not x:
            continue
        if x.get("source") == "STM_UART":
            check_status(x, boots, idle=not session.drive.q)
            continue
        if not session.drive.q and not x.get("k44"):
            assert x["phase"] == "WAIT" and x["owner"] == 0
            continue
        sample = None
        if "twist" in trace[i + 1]:
            sample = trace[i + 1]["stamp"], tuple(trace[i + 1]["twist"])
        # The saved SET carries age=1 ms. Use that age only to reproduce its text.
        command = session.update(x, sample, sample[0] + 1_000_000 if sample else 0)
        if command:
            emitted.append(session.validate(command))
    assert emitted == [r["sent"] for r in trace if "sent" in r]
    assert len(emitted) == 4 and session.proven and session.drive.finished
    assert trace[-1]["done"] and trace[-2]["received"]["still"] == [80336, 80436]
    _, ready, click, done = z.read("pc/zero.log").decode().splitlines()
    assert "operator confirmed" in click and "반납 완료" in done
    a, c, d = (datetime.fromisoformat(s.split()[0]) for s in (ready, click, done))
    print(
        "ROS 2 SET L=0 R=0, LINK_OK, RELEASE. Offer to click, click to result:",
        c - a,
        d - c,
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    with ZipFile(HERE / "capture.zip") as z, TemporaryDirectory() as tmp:
        assert z.testzip() is None
        (b, t), first = read(z, Path(tmp), "drive")
        (other,), second = read(z, Path(tmp), "end")
        assert other["esp_boot"] != b["esp_boot"] and other["stm_boot"] != b["stm_boot"]
        browser(b, first)
        handoff(z, b, t, first)
        browser(other, second)
