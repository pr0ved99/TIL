"""Verify turn 11 from three recorded streams. No board or ROS connection."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183
from monitor_wifi183 import History, consume


def review():
    with ZipFile(HERE / "capture.zip") as archive, TemporaryDirectory() as temp:
        pc = list(map(json.loads, archive.open("drive/turn.jsonl")))
        esp, stm = pc[0]["boots"]
        history = History()
        ids = []
        for page in map(json.loads, archive.open("drive/wire.jsonl")):
            consume(history, page)
            lines = page.get("body", "").splitlines()
            if lines and lines[0].startswith(f"W183,1,{esp},"):
                ids.extend(int(line.split(",")[0]) for line in lines[1:])
        (trial,) = history.trials.values()
        assert [trial["esp_boot"], trial["stm_boot"]] == [esp, stm]
        assert ids == list(range(1, 4345))
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            archive.extract("drive/" + name, temp)
        usb, audit = replay(Path(temp) / "drive")
        (result,) = [track183(line) for line in archive.open("drive/raw.bin")
                     if line.startswith(b"TRK183,")]

    assert len(usb) == 1851 and audit.issues == 0
    assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
    on, off = result["gd_on"], result["gd_off"]
    assert (off - on, result["gd_reason"], result["gd_updates"]) == (2000, "time", 17)
    assert all(x["k1"] == "BOTH_LOW" and x["reason"] == "ESTOP_ACTIVE"
               and not any(x[k] for k in ("left_pwm_permille", "right_pwm_permille",
                                          "left_cps", "right_cps")) for x in usb[-100:])

    sent = [r["sent"] for r in pc if "sent" in r]
    assert len(sent) == 39 and sent[0] == "HELLO"
    assert sent[1].startswith("BV,DV1_RUN,") and sent[1].endswith(",v=WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774")
    assert all(s.startswith("BV,DV1_SET,") and ",sel=1,l=500,r=-500,age=" in s for s in sent[2:])
    rx = [(r["ms"], r["received"]) for r in pc if "received" in r]
    acks = [(ms, x) for ms, x in rx if x.get("kind") == "pv_ack"]
    assert [x["q"] for _, x in acks] == list(range(1, 39))
    assert all(x["accepted"] is True and x["boot"] == esp for _, x in acks)
    first_ms, first = next((ms, x) for ms, x in rx if x.get("phase") == "LINK_STOP")
    end_ms, end = rx[-1]
    assert (first["state"], end["phase"], end["state"]) == ("OUTPUT_OFF", "LINK_OK", "STOPPED")
    assert pc[-1]["done"] and pc[-1]["reason"] == "TIME_LIMIT"
    assert acks[-1][0] < first_ms < end_ms
    assert all(x["reason"] == "TIME_LIMIT" and x["source"] == "ros2" and x["fresh"]
               and (x["boot"], x["stm"], x["control"]) == (esp, stm, trial["dv1_begin"]["control"])
               and x["session"] == x["owner"] == acks[-1][1]["session"]
               and (x["accepted"], x["applied"]) == (37, 35) for x in (first, end))
    assert not any(end[k] for k in ("left", "right", "lc", "rc"))

    events = trial["events"]
    targets = [x for x in events if x.get("dv1") == "SET"]
    assert [x["target_seq"] for x in targets] == list(range(1, 38))
    assert all(x["targets"] == [500, -500] for x in targets)
    last = [x for x in events if x.get("dv1") == "WS_SET"][-1]
    assert last["q"] == 38 and last["decision"] == "accepted"
    stopped = [x for x in events if x.get("dv1") == "FEEDBACK"][-2:]
    assert [x["state"] for x in stopped] == ["OUTPUT_OFF", "STOPPED"]
    assert all(x["end_reason"] == "TIME_LIMIT" and x["control"] == end["control"]
               and x["tx"] == trial["base"] + 37 and x["applied_seq"] == 35 for x in stopped)
    assert stopped[0]["esp_rx_ms"] - last["ws_rx_ms"] == 33

    tel = [x for x in history.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)]
    moving = [x for x in tel if on <= x["tel_ms"] < off]
    assert len(moving) == 20 and all(0 < x["left_pwm_permille"] <= 180 and
                                    -180 <= x["right_pwm_permille"] < 0 for x in moving)
    after = [x for x in tel if x["tel_ms"] >= off]
    assert not any(x["left_pwm_permille"] or x["right_pwm_permille"] for x in after)
    quiet = [x for x in after if x["tel_ms"] in end["still"]]
    assert [x["tel_ms"] for x in quiet] == end["still"] == [off + 402, off + 502]
    assert all(x["state"] == "DISARMED" and not x["left_cps"] and not x["right_cps"]
               and [x["left_count"], x["right_count"]] == end["counts"] for x in quiet)
    print(f"PWM {off-on} ms, SET 37/37, no rejected SET, {len(after)} zero-output reports")
    print(f"PC last ACK {acks[-1][0]} ms, LINK_STOP {first_ms} ms, LINK_OK {end_ms} ms")
    print("STOPPED", end["reason"], end["still"], end["counts"], "USB", len(usb), "issues", audit.issues)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the evidence.")
    review()
