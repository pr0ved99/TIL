"""Replay the fifth DV1 turn capture offline. Require the actual PC release receipt."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402

sys.path.insert(0, str(HERE.parents[4] / "05_ROS2_Integration/bench/nav2_first_goal"))
from ros2_drive import Drive  # noqa: E402
from ros2_turn import PLAN, TURN, ZERO  # noqa: E402


def replay_drive(pc):
    # The capture stores the encoded age in whole milliseconds. Reuse that age.
    drive = Drive(PLAN)
    assert [tuple(row["twist"]) for row in pc if "stamp" in row] == [ZERO] + [TURN] * 38
    for i, row in enumerate(pc):
        if "received" not in row:
            continue
        sample, now, expected = None, 0, None
        if "stamp" in pc[i + 1]:
            src = pc[i + 1]
            sample = src["stamp"], tuple(src["twist"])
            expected = pc[i + 2]["sent"]
            now = src["stamp"] + int(expected.partition(",age=")[2] or 0) * 1_000_000
        assert drive.update(row["received"], sample, now) == expected
        assert drive.finished == (row["received"].get("phase") == "LINK_OK")
    assert drive.finished and drive.last_ack == drive.q == 39
    assert drive.rejected_set is None and drive.release() is None


def check_pc(pc):
    replay_drive(pc)
    esp, stm = pc[0]["boots"]
    sent = [x["sent"] for x in pc if "sent" in x]
    assert len(sent) == 40 and sent[0] == "HELLO"
    assert sent[1] == f"BV,DV1_RUN,b={esp},s=1,q=1,k=1,v=WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774"
    for q, wire in enumerate(sent[2:], 2):
        assert wire.startswith(f"BV,DV1_SET,b={esp},s=1,q={q},k=")
        assert ",sel=1,l=500,r=-500,age=" in wire
    rx = [x["received"] for x in pc if "received" in x]
    acks = [x for x in rx if x.get("kind") == "pv_ack"]
    assert [(x["boot"], x["session"], x["q"], x["accepted"]) for x in acks] == [
        (esp, 1, q, True) for q in range(1, 40)]
    active = [x for x in rx if x.get("phase") in ("LINK", "LINK_STOP", "LINK_OK")]
    assert active[0]["phase"] == "LINK" and active[-1] == rx[-1]
    assert all((x["boot"], x["stm"], x["session"], x["control"], x["owner"], x["source"])
               == (esp, stm, 1, 1, 1, "ros2") and x["fresh"] and x["drive"] for x in active)
    off = next(i for i, x in enumerate(pc) if x.get("received", {}).get("phase") == "LINK_STOP")
    assert pc[off]["received"]["state"] == "OUTPUT_OFF"
    assert pc[off]["received"]["reason"] == "TIME_LIMIT"
    assert not any("sent" in x for x in pc[off:])
    end = active[-1]
    assert (end["phase"], end["state"], end["reason"]) == ("LINK_OK", "STOPPED", "TIME_LIMIT")
    assert end["still"] == [25636, 25736] and end["tick"] == end["still"][-1]
    assert not any(end[k] for k in ("left", "right", "lc", "rc"))
    assert (end["accepted"], end["applied"]) == (37, 36)
    assert not any("error" in x for x in pc)
    assert pc[-1]["done"] is True and pc[-1]["reason"] == "TIME_LIMIT" and pc[-1]["applied"] == 36
    assert pc[-2]["received"] == end
    print("PC LINK_STOP to LINK_OK (ms)", pc[-2]["ms"] - pc[off]["ms"], "all 38 SETs accepted")
    return esp, stm, end


def review(z, folder):
    esp, stm, end = check_pc(list(map(json.loads, z.open("drive/turn.jsonl"))))
    history, ids, bad = History(), [], []
    for page in map(json.loads, z.open("drive/wire.jsonl")):
        consume(history, page)
        lines = page.get("body", "").splitlines()
        if not lines:
            continue
        bad.extend(line for line in lines[1:] if ",X," in line)
        if lines[0].startswith(f"W183,1,{esp},"):
            ids.extend(int(line.split(",")[0]) for line in lines[1:])
    assert bad == ["2265,57711,X,rx"]
    assert (history.errors, history.missing, history.before_start) == (1, 53, 0)
    assert ids == list(range(54, ids[-1] + 1)) and ids[-1] >= 1054
    ((key, trial),) = history.trials.items()
    assert trial == json.loads(z.read(f"drive/trial-{key}.json"))
    assert (trial["esp_boot"], trial["stm_boot"], trial["base"]) == (esp, stm, 1418636209)
    events = trial["events"]
    assert events[0]["stream_id"] == 806 and events[0]["owner"] == "ros2"
    sets = [x for x in events if x.get("dv1") == "SET"]
    assert [(x["target_seq"], x["targets"]) for x in sets] == [(q, [500, -500]) for q in range(1, 39)]
    replies = [x for x in events if x.get("dv1") == "FEEDBACK"]
    assert [r["reply_seq"] for r in replies] == list(range(1, 50))
    off, stop = replies[-2:]
    assert (off["state"], stop["state"]) == ("OUTPUT_OFF", "STOPPED")
    assert sets[-1]["esp_rx_ms"] + 7 == off["esp_rx_ms"]
    for r in (off, stop):
        assert (r["owner"], r["control"], r["tx"], r["end_reason"]) == (
            "ros2", end["control"], trial["base"] + end["accepted"], end["reason"])
        assert (r["accepted_seq"], r["applied_seq"]) == (end["accepted"], end["applied"])

    tel = {x["stream_id"]: x for x in history.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)}
    moving = [x for x in tel.values() if x["left_pwm_permille"] or x["right_pwm_permille"]]
    assert len(moving) == 20
    assert all(150 <= x["left_pwm_permille"] <= 174 and -175 <= x["right_pwm_permille"] <= -150
               for x in moving)
    assert tel[1035]["state"] == "DISARMED" and tel[1035]["tel_ms"] == 25336
    assert (tel[1035]["left_cps"], tel[1035]["right_cps"]) == (480, -430)
    assert off["stream_id"] < 1035 < 1049 < stop["stream_id"] < 1054
    for idx, tick in zip((1049, 1054), end["still"], strict=True):
        row = tel[idx]
        assert row["tel_ms"] == row["encoder_ms"] == tick
        assert row["state"] == "DISARMED" and row["last_seq"] == stop["tx"]
        assert [row["left_count"], row["right_count"]] == end["counts"] == ["891", "-804"]
        assert not any(row[k] for k in ("left_pwm_permille", "right_pwm_permille", "left_cps", "right_cps"))

    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract("drive/" + name, folder)
    samples, monitor = replay(folder / "drive")
    assert (len(samples), monitor.issues, monitor.problem) == (2989, 2, "trailing partial USB record")
    assert all(x["issues"] == 1 for x in samples if x["boot"] == 2 and x["ms"] >= 23334)
    assert z.read("drive/raw.bin").endswith(b"IMU_G")
    raw = z.read("drive/raw.bin").splitlines(keepends=True)
    (result,) = [track183(line) for line in raw if line.startswith(b"TRK183,")]
    assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
    assert (result["gd_on"], result["gd_off"], result["gd_reason"], result["gd_updates"]) == (
        23334, 25334, "time", 17)
    status = list(map(json.loads, z.open("drive/status.jsonl")))
    for x in status[:100] + status[-100:]:
        assert x["pair41"]["state"] == "MATCH" and x["reason"] == "ESTOP_ACTIVE"
        assert x["k1"]["state"] == "BOTH_LOW" and x["encoder_valid"]
        assert not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    print(key, "PWM ms", result["gd_off"] - result["gd_on"], "still ms", end["still"])
    print("USB", len(samples), "issues", monitor.issues, monitor.problem)
    print("status", len(status), "TEL", len(history.rows), "wire gap before BEGIN", history.missing)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the evidence.")
    with ZipFile(HERE / "capture.zip") as archive, TemporaryDirectory() as tmp:
        review(archive, Path(tmp))
