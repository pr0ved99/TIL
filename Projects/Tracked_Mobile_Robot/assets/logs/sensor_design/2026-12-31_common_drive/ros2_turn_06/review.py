"""Replay turn 06 offline. An acknowledged release is not a RELEASE stop."""
from datetime import datetime
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402


def check_pc(archive):
    pc = list(map(json.loads, archive.open("drive/turn.jsonl")))
    esp, stm = pc[0]["boots"]
    sent = [x for x in pc if "sent" in x]
    assert len(sent) == 16 and sent[0]["sent"] == "HELLO"
    assert sent[1]["sent"] == f"BV,DV1_RUN,b={esp},s=1,q=1,k=1,v=WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774"
    for q, row in enumerate(sent[2:-1], 2):
        assert row["sent"].startswith(f"BV,DV1_SET,b={esp},s=1,q={q},k=")
        assert ",sel=1,l=500,r=-500,age=" in row["sent"]
    assert sent[-1]["sent"] == f"BV,RELEASE,b={esp},s=1,q=15,sel=1"
    received = [x["received"] for x in pc if "received" in x]
    acks = [x for x in received if x.get("kind") == "pv_ack"]
    assert [(a["boot"], a["session"], a["q"], a["accepted"]) for a in acks] == [
        (esp, 1, q, True) for q in range(1, 16)]
    key_up, = [x.split()[0] for x in archive.read("pc/operator.log").decode().splitlines()
               if x.endswith(" release")]
    elapsed = datetime.fromisoformat(key_up) - datetime.fromisoformat(pc[0]["pressed"])
    up_ms = elapsed.total_seconds() * 1000
    before = pc[pc.index(sent[-1]) - 1]
    assert before["received"] == acks[-2]
    assert sent[-2]["ms"] <= up_ms < before["ms"] == sent[-1]["ms"]
    print("PC button-up to RELEASE log (approx ms)", round(sent[-1]["ms"] - up_ms, 1))
    assert not any(x.get("done") for x in pc) and "stop confirmed: FAULT" in pc[-1]["error"]
    last = received[-1]
    assert (last["boot"], last["stm"], last["source"], last["control"]) == (esp, stm, "ros2", 1)
    assert (last["phase"], last["state"], last["reason"]) == ("LINK_ABORTED", "STOPPED", "FAULT")
    assert last["still"] == [30234, 30334] and last["tick"] == last["still"][-1]
    assert not any(last[k] for k in ("left", "right", "lc", "rc"))
    return esp, stm, last


def review(archive, folder):
    esp, stm, last = check_pc(archive)
    history, ids, invalid = History(), [], []
    for page in map(json.loads, archive.open("drive/wire.jsonl")):
        consume(history, page)
        lines = page.get("body", "").splitlines()
        invalid.extend(row for row in lines[1:] if ",X," in row)
        if lines and lines[0].startswith(f"W183,1,{esp},"):
            ids.extend(int(row.split(",")[0]) for row in lines[1:])
    assert invalid == ["36865,918360,X,rx"] and history.errors == 1
    assert history.missing == history.before_start == 33625
    assert ids == list(range(1, 8732))
    (key, trial), = history.trials.items()
    assert trial == json.loads(archive.read(f"drive/trial-{key}.json"))
    assert (trial["esp_boot"], trial["stm_boot"], trial["wifi_gap"]) == (esp, stm, 0)
    events = trial["events"]
    sets = [x for x in events if x.get("dv1") == "SET"]
    assert [(s["target_seq"], s["targets"]) for s in sets] == [(i, [500, -500]) for i in range(1, 14)]
    end, = [x for x in events if x.get("dv1") == "END"]
    assert end["requested_end"] == "RELEASE" and end["tx"] == sets[-1]["tx"] + 1
    replies = [x for x in events if x.get("dv1") == "FEEDBACK"]
    assert [x["reply_seq"] for x in replies] == list(range(1, 18))
    off, stop = replies[-2:]
    assert end["stream_id"] < off["stream_id"] < stop["stream_id"]
    assert (off["state"], stop["state"]) == ("OUTPUT_OFF", "STOPPED")
    for row in (off, stop):
        assert (row["tx"], row["end_reason"]) == (sets[-1]["tx"], "FAULT")
        assert (row["accepted_seq"], row["applied_seq"]) == (last["accepted"], last["applied"]) == (13, 9)
    print("ESP END tx / terminal tx", end["tx"], stop["tx"], "STOPPED", stop["end_reason"])

    for name in ("raw.bin", "rx.time", "status.jsonl"):
        archive.extract("drive/" + name, folder)
    samples, monitor = replay(folder / "drive")
    assert (len(samples), monitor.issues, monitor.problem) == (2996, 1, "trailing partial USB record")
    raw = archive.read("drive/raw.bin")
    assert raw.endswith(b"IMU_GYRO,r")
    result, = [track183(line) for line in raw.splitlines(keepends=True) if line.startswith(b"TRK183,")]
    assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
    assert (result["gd_on"], result["gd_off"], result["gd_reason"], result["gd_updates"]) == (
        29534, 29836, "feedback", 0)
    assert (result["gd_last_l_count"], result["gd_last_r_count"]) == (48, -55)
    tel = [x for x in history.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)]
    pwm = [(x["tel_ms"], x["left_pwm_permille"], x["right_pwm_permille"]) for x in tel
           if x["left_pwm_permille"] or x["right_pwm_permille"]]
    assert pwm == [(t, 150, -150) for t in (29634, 29734, 29834)]
    speeds = [(x["left_cps"], x["right_cps"]) for x in tel if 29734 <= x["tel_ms"] <= 29934]
    assert speeds == [(320, -260), (160, -230), (0, -60)]
    assert tuple(sum(x[i] for x in speeds) // 10 for i in (0, 1)) == (48, -55)
    for x in tel:
        if x["tel_ms"] in last["still"]:
            assert x["state"] == "DISARMED" and x["last_seq"] == stop["tx"]
            assert [x["left_count"], x["right_count"]] == last["counts"] == ["15", "-17"]
            assert not any(x[k] for k in ("left_cps", "right_cps"))
    assert [x["tel_ms"] for x in tel if x["tel_ms"] in last["still"]] == last["still"]
    after = [x for x in tel if x["tel_ms"] > result["gd_off"]]
    assert len(after) == 1928
    status = list(map(json.loads, archive.open("drive/status.jsonl")))
    for x in status[:100] + status[-100:]:
        assert x["pair41"]["state"] == "MATCH" and x["reason"] == "ESTOP_ACTIVE"
        assert x["k1"]["state"] == "BOTH_LOW" and x["encoder_valid"]
        assert not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    print(key, "output ms", result["gd_off"] - result["gd_on"], "still", last["still"])
    print("USB", len(samples), "status", len(status), "zero PWM after off", len(after))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the evidence.")
    with ZipFile(HERE / "capture.zip") as capture, TemporaryDirectory() as tmp:
        review(capture, Path(tmp))
