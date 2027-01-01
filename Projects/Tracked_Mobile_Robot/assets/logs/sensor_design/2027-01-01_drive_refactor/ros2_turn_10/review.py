"""Compare the two recorded turns offline. Never fill missing PC replies from Wi-Fi."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183
from monitor_wifi183 import History, consume

BASELINE = HERE.parents[1] / "2026-12-31_common_drive/ros2_turn_05/capture.zip"


def inspect(path):
    with ZipFile(path) as z, TemporaryDirectory() as temp:
        history = History()
        for page in map(json.loads, z.open("drive/wire.jsonl")):
            consume(history, page)
        (trial,) = history.trials.values()
        rows = list(map(json.loads, z.open("drive/turn.jsonl")))
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract("drive/" + name, temp)
        usb, monitor = replay(Path(temp) / "drive")
        raw = z.read("drive/raw.bin").splitlines(keepends=True)
        (result,) = [track183(line) for line in raw if line.startswith(b"TRK183,")]
    assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
    assert rows[0]["boots"] == [trial["esp_boot"], trial["stm_boot"]]
    frames = [x["sent"] for x in rows if "sent" in x]
    assert frames[0] == "HELLO" and frames[1].endswith(",v=WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774")
    assert sum(",DV1_SET," in x for x in frames) == 38
    assert all(",sel=1,l=500,r=-500,age=" in x for x in frames if ",DV1_SET," in x)
    rx = [x["received"] for x in rows if "received" in x]
    acks = [x for x in rx if x.get("kind") == "pv_ack"]
    assert [x["q"] for x in acks] == list(range(1, 40))
    assert all(x["accepted"] is True for x in acks[:-1])
    ev = trial["events"]
    ending = [x for x in ev if x.get("dv1") == "FEEDBACK"][-2:]
    assert [x["state"] for x in ending] == ["OUTPUT_OFF", "STOPPED"]
    assert all(x["end_reason"] == "TIME_LIMIT" and x["owner"] == "ros2"
               and x["control"] == ev[0]["control"] and x["tx"] == trial["base"] + x["accepted_seq"]
               for x in ending)
    targets = [x for x in ev if x.get("dv1") == "SET"]
    assert all(x["targets"] == [500, -500] for x in targets)
    on, off = result["gd_on"], result["gd_off"]
    assert off - on == 2000 and result["gd_reason"] == "time" and result["gd_updates"] == 17
    tel = [x for x in history.rows if [x["esp_boot"], x["stm_boot"]] == rows[0]["boots"]]
    assert all(x["left_pwm_permille"] > 0 > x["right_pwm_permille"]
               for x in tel if on <= x["tel_ms"] < off)
    after = [x for x in tel if x["tel_ms"] > off]
    assert after and not any(x["left_pwm_permille"] or x["right_pwm_permille"] for x in after)
    quiet = [x for x in after if x["state"] == "DISARMED" and x["last_seq"] == ending[-1]["tx"]
             and not x["left_cps"] and not x["right_cps"]]
    a, b = quiet[:2]
    assert b["tel_ms"] - a["tel_ms"] == 100
    assert (a["left_count"], a["right_count"]) == (b["left_count"], b["right_count"])
    print(path.parent.name, "PWM ms", off-on, "USB rows", len(usb), "issues", monitor.issues,
          "quiet TEL delays", a["tel_ms"]-off, b["tel_ms"]-off, "UART SETs", len(targets))
    if path == BASELINE:
        assert acks[-1]["accepted"] and rows[-1]["done"] and rx[-1]["phase"] == "LINK_OK"
        return
    assert len(targets) == 37 and acks[-1]["accepted"] is False
    assert rows[-3]["received"] == acks[-1] and rows[-2]["sent"].endswith(",q=40,sel=1")
    assert sum(",RELEASE," in x for x in frames) == 1 and "acknowledgement" in rows[-1]["error"]
    assert not any(x.get("phase") in ("LINK_STOP", "LINK_OK") for x in rx)
    (late,) = [x for x in ev if x.get("dv1") == "WS_SET" and x["q"] == 39]
    assert late["decision"] == "owner" and late["target_seq"] == 0
    assert late["ws_rx_ms"] - ending[0]["esp_rx_ms"] == 14
    assert [x["tel_ms"] for x in quiet[:2]] == [38634, 38734]
    assert (history.missing, history.errors) == (63, 1)
    assert [x["issues"] for x in usb if x["boot"] == 2 and on <= x["ms"] <= b["tel_ms"]] == [1]*26
    assert usb[-1]["k1"] == "BOTH_LOW" and usb[-1]["reason"] == "ESTOP_ACTIVE"
    print("SET q=39 refused 14 ms after OUTPUT_OFF. Board stop observed. PC return unconfirmed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to verify the capture.")
    inspect(BASELINE)
    inspect(HERE / "capture.zip")
