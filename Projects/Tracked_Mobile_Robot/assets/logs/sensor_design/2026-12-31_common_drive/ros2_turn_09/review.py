"""Reconcile DV1 turn 09 from the single archived operator, UART and Wi-Fi capture."""
from datetime import datetime, timedelta
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402


def operator(z):
    rows = list(map(json.loads, z.open("drive/turn.jsonl")))
    start, finish = rows[0], rows[-1]
    assert start["drop_control"] and start["seconds"] == 2
    assert start["plan"] == "WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774"
    assert finish == {"ms": 1119, "control_dropped": True, "ticks": [27643, 27743]}
    assert not any("done" in r or "error" in r for r in rows)
    esp, stm = start["boots"]
    sent = [r["sent"] for r in rows if "sent" in r]
    assert len(sent) == 14 and sent[0] == "HELLO"
    assert sent[1].startswith(f"BV,DV1_RUN,b={esp},s=1,q=1,k=")
    assert sent[1].endswith(",v=" + start["plan"])
    for q, frame in enumerate(sent[2:], 2):
        assert frame.startswith(f"BV,DV1_SET,b={esp},s=1,q={q},k=")
        assert ",sel=1,l=500,r=-500,age=" in frame
    responses = [r["received"] for r in rows if "received" in r]
    acks = [(v["boot"], v["session"], v["q"], v["accepted"]) for v in responses
            if v.get("kind") == "pv_ack"]
    assert acks == [(esp, 1, q, True) for q in range(1, 14)]
    for tick in finish["ticks"]:
        view = next(v for v in responses if v.get("tick") == tick and v.get("phase") == "LINK")
        assert (view["boot"], view["stm"], view["control"], view["source"]) == (esp, stm, 1, "ros2")
        assert view["owner"] == view["session"] == 1 and view["goal"] == [500, -500]
        assert view["left"] > 0 > view["right"] and view["lc"] > 0 > view["rc"]
    return esp, stm, datetime.fromisoformat(start["pressed"]) + timedelta(milliseconds=finish["ms"])


def radio(z, esp, stm):
    h = History()
    ids, invalid = [], []
    for entry in map(json.loads, z.open("drive/wire.jsonl")):
        consume(h, entry)
        lines = entry.get("body", "").splitlines()
        invalid.extend(s for s in lines[1:] if ",X," in s)
        if lines and lines[0].startswith(f"W183,1,{esp},"):
            ids.extend(int(s.split(",")[0]) for s in lines[1:])
    assert h.before_start == h.missing == 34606
    assert ids == list(range(1, 9764))
    assert invalid == ["36859,917745,X,rx", "974,23651,X,gap"] and h.errors == 2
    (key, trial), = h.trials.items()
    assert json.loads(z.read(f"drive/trial-{key}.json")) == trial
    assert (trial["esp_boot"], trial["stm_boot"], trial["wifi_gap"]) == (esp, stm, 0)
    events = trial["events"]
    begin, = [ev for ev in events if ev.get("dv1") == "BEGIN"]
    assert begin["owner"] == "ros2" and begin["control"] == 1
    assert ",G,I,150,180,100,200,150,150,180,100,200,150,250,02,AUT,AUT," in begin["wire"]
    assert not any(ev.get("dv1") == "END" for ev in events)
    req = [ev for ev in events if ev.get("dv1") == "SET"]
    assert [r["target_seq"] for r in req] == list(range(1, 13))
    assert all(r["targets"] == [500, -500] for r in req)
    replies = [ev for ev in events if ev.get("dv1") == "FEEDBACK"]
    assert [r["reply_seq"] for r in replies] == list(range(1, 17))
    off, stop = replies[-2:]
    assert (off["state"], stop["state"]) == ("OUTPUT_OFF", "STOPPED")
    for x in (off, stop):
        assert x["end_reason"] == "FAULT" and x["tx"] == req[-1]["tx"] == begin["tx"] + 12
        assert x["accepted_seq"] == x["applied_seq"] == 12
    assert req[-1]["stream_id"] < off["stream_id"] < 974 < stop["stream_id"]
    assert (off["esp_rx_ms"], stop["esp_rx_ms"]) == (23562, 23920)
    print("W183 sequence", ids[0], ids[-1], "K1 gap after OUTPUT_OFF (ms)", 23651-off["esp_rx_ms"])
    tel = [x for x in h.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)]
    return trial, tel


def verify(z, folder):
    esp, stm, closed = operator(z)
    trial, tel = radio(z, esp, stm)
    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract("drive/" + name, folder)
    reports, monitor = replay(folder / "drive")
    assert len(reports) == 2998 and monitor.issues == 2
    assert monitor.problem == "trailing partial USB record"
    assert [x["seq"] for x in reports if x["boot"] == 2] == list(range(1, 2475))
    raw = z.read("drive/raw.bin").splitlines(keepends=True)
    assert raw[-1] == b"CURRE"
    assert sum(line.startswith(b"K1,seq=9208,") and b"IMU_PKT" in line for line in raw) == 1
    i, = [i for i, line in enumerate(raw) if line.startswith(b"TRK183,")]
    result = track183(raw[i])
    assert result == trial["stm_result"] and result["gd_base"] == trial["base"] == 1033616411
    on, off = result["gd_on"], result["gd_off"]
    assert (on, off, result["gd_reason"], result["gd_updates"]) == (27545, 27857, "cancel", 1)
    assert (result["gd_last_l_count"], result["gd_last_r_count"]) == (121, -110)
    stamp, index = z.read("drive/rx.time").decode().splitlines()[i + 1].split()
    assert int(index) == i + 1
    delay = (datetime.fromisoformat(stamp) - closed).total_seconds() * 1000
    assert 25 < delay < 28
    print("PWM duration (ms)", off-on, "PC drop to USB result receipt (ms)", round(delay, 1))
    k1 = [x for x in reports if x["boot"] == 2 and 274 <= x["seq"] <= 278]
    assert [x["ms"] for x in k1] == list(range(27643, 28044, 100))
    assert all(x["k1"] == "BOTH_HIGH" and x["usb_err"] == 0 for x in k1)
    motion = [x for x in tel if x["left_pwm_permille"] or x["right_pwm_permille"]]
    assert [x["tel_ms"] for x in motion] == [27643, 27743, 27843]
    assert all(0 < x["left_pwm_permille"] <= 180 and -180 <= x["right_pwm_permille"] < 0
               and x["left_cps"] > 0 > x["right_cps"] for x in motion)
    after = [x for x in tel if x["tel_ms"] > off]
    assert len(after) == 2198
    assert [x["tel_ms"] for x in after] == list(range(27943, after[-1]["tel_ms"]+1, 100))
    assert all(not x["left_pwm_permille"] and not x["right_pwm_permille"] for x in after)
    assert all(x["last_seq"] == trial["base"] + 4095 and x["pair"] == "CANCEL" for x in after)
    assert (after[0]["left_cps"], after[0]["right_cps"]) == (330, -360)
    assert [(x["tel_ms"], x["left_cps"], x["right_cps"]) for x in after[3:]
            if x["left_cps"] or x["right_cps"]] == [(37643, 0, 10)]
    still = after[3:5]
    assert [x["tel_ms"] for x in still] == [28243, 28343]
    for x in still:
        assert x["state"] == "DISARMED" and not x["left_cps"] and not x["right_cps"]
        assert (x["left_count"], x["right_count"]) == ("112", "-110")
    assert all(x["reason"] == "ESTOP_ACTIVE" for x in after[5:] if x["left_cps"] or x["right_cps"])
    status = list(map(json.loads, z.open("drive/status.jsonl")))
    for state, rows in (("MATCH", status[:100]), ("CANCEL", status[-100:])):
        for x in rows:
            assert x["pair41"]["state"] == state and x["reason"] == "ESTOP_ACTIVE"
            assert x["k1"]["state"] == "BOTH_LOW"
            assert not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    print("Still TELs after PWM off (ms)", [x["tel_ms"]-off for x in still])
    print("USB samples", len(reports), "issues", monitor.issues, monitor.problem)
    print("No additional PWM in", len(after), "TELs. Last status", status[-1]["local_time"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    with ZipFile(HERE / "capture.zip") as capture, TemporaryDirectory() as temp:
        verify(capture, Path(temp))
