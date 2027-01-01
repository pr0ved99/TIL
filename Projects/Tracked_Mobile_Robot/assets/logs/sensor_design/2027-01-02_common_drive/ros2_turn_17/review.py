"""Replay manual D release from run 17. Reads local files only."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183
from monitor_wifi183 import History, consume

SHA256 = "1c41d1614dc86dc41eeda5192bdad532f909f036c6feecb808b0825991efa9b6"


def read_capture():
    path = HERE / "capture.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA256
    with ZipFile(path) as z, TemporaryDirectory() as temp:
        pc = list(map(json.loads, z.open("drive/turn.jsonl")))
        esp, stm = pc[0]["boots"]
        assert (esp, stm) == (613213093, 174440949)
        h, ids = History(), []
        for page in map(json.loads, z.open("drive/wire.jsonl")):
            consume(h, page)
            lines = page.get("body", "").splitlines()
            if lines and lines[0].startswith(f"W183,1,{esp},"):
                assert not any(",X," in line for line in lines[1:])
                ids.extend(int(line.split(",")[0]) for line in lines[1:])
        assert ids == list(range(1, 6203))
        assert h.errors == 1 and h.problem == "#59171 X,rx"
        trial, = h.trials.values()
        assert trial == json.loads(z.read(f'drive/trial-{esp}-{stm}-{trial["base"]}.json'))
        assert (trial["esp_boot"], trial["stm_boot"], trial["wifi_gap"]) == (esp, stm, 0)
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract("drive/" + name, temp)
        usb, audit = replay(Path(temp) / "drive")
        result, = (track183(line) for line in z.open("drive/raw.bin") if line.startswith(b"TRK183,"))
        assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
        tail = list(map(json.loads, z.open("drive/status.jsonl")))[-100:]
    assert len(usb) == 2453 and audit.issues == 2 and audit.problem == "K1 frame"
    assert usb[0]["issues"] == 1 and all(x["issues"] == 2 for x in usb if x["boot"] == 2)
    assert len(tail) == 100 and all(
        (x["boot_id"], x["pair41"]["stm"]) == (esp, stm)
        and x["pair41"]["state"] == "MATCH" and x["reason"] == "ESTOP_ACTIVE"
        and x["k1"]["state"] == "BOTH_LOW"
        and not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
        for x in tail)
    tel = {x["tel_ms"]: x for x in h.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)}
    return pc, trial, usb, tel


def check_requests(pc, trial):
    esp, stm = pc[0]["boots"]
    assert pc[0]["direction"] == "RIGHT" and pc[0]["seconds"] == 5
    assert pc[0]["plan"] == "WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w50500508E30"
    sent = [x for x in pc if "sent" in x]
    assert len(sent) == 29 and sent[0]["sent"] == "HELLO"
    run = sent[1]
    assert run["sent"] == f'BV,DV1_RUN,b={esp},s=1,q=1,k=1,v={pc[0]["plan"]}'
    assert (run["ms"], run["s41_ms"], run["estimated_age_ms"]) == (145, 31375, 57)
    assert not any("skipped_k44" in x for x in pc)
    assert all(x["sent"].startswith(f"BV,DV1_SET,b={esp},s=1,q={i},")
               and ",sel=1,l=500,r=-500,age=" in x["sent"] for i, x in enumerate(sent[2:-1], 2))
    assert sent[-1]["sent"] == f"BV,RELEASE,b={esp},s=1,q=28,sel=1"
    release = sent[-1]["ms"]
    rx = [(x["ms"], x["received"]) for x in pc if "received" in x]
    assert [x["k44"] for _, x in rx if x.get("phase") == "WAIT"] == [0, 1]
    assert [(x["pair41"]["ms"], x["pair41"]["age_ms"]) for t, x in rx
            if t < run["ms"] and "pair41" in x] == [(31175, 174), (31375, 33)]
    acks = [x for _, x in rx if x.get("kind") == "pv_ack"]
    assert [x["q"] for x in acks] == list(range(1, 29))
    assert all(x["accepted"] and x["boot"] == esp and x["session"] == 1 for x in acks)
    events = trial["events"]
    assert [x["dv1"] for x in events if x.get("dv1") in ("BEGIN", "SET", "END")] == (
        ["BEGIN"] + ["SET"] * 26 + ["END"])
    web = [x for x in events if x.get("dv1") == "WS_SET"]
    assert [x["q"] for x in web] == list(range(2, 28)) and all(x["decision"] == "accepted" for x in web)
    sets = [x for x in events if x.get("dv1") == "SET"]
    assert [x["target_seq"] for x in sets] == list(range(1, 27))
    assert all(x["targets"] == [500, -500] for x in sets)
    assert trial["dv1_end"]["requested_end"] == "RELEASE"
    feedback = [x for x in events if x.get("dv1") == "FEEDBACK"][-2:]
    assert [x["state"] for x in feedback] == ["OUTPUT_OFF", "STOPPED"]
    assert all(x["end_reason"] == "RELEASE" and x["tx"] == trial["dv1_end"]["tx"]
               and (x["accepted_seq"], x["applied_seq"]) == (26, 25) for x in feedback)
    closing = [(t, x) for t, x in rx if x.get("phase") in ("LINK_STOP", "LINK_OK")]
    assert all((x["boot"], x["stm"], x["owner"], x["session"], x["control"]) == (esp, stm, 1, 1, 1)
               and x["source"] == "ros2" and x["reason"] == "RELEASE" for _, x in closing)
    off, stopped = (next(t for t, x in closing if x["state"] == s) for s in ("OUTPUT_OFF", "STOPPED"))
    done, last = closing[-1]
    assert (release, off, stopped, done) == (1798, 1865, 2407, 2536)
    assert last["phase"] == "LINK_OK" and last["state"] == "STOPPED"
    assert not any(last[k] for k in ("left", "right", "lc", "rc"))
    assert pc[-1] == dict(ms=done, done=True, reason="RELEASE", applied=25)
    print("RUN 1 / SET 26 / RELEASE 1, no further commands")
    print("PC receipt after RELEASE (ms):", off-release, stopped-release, done-release)
    return last


def check_output(trial, usb, tel, last):
    result = trial["stm_result"]
    on, off = result["gd_on"], result["gd_off"]
    assert (on, off, result["gd_reason"], result["gd_updates"]) == (32035, 33106, "dv_end", 8)
    active = [x for x in tel.values() if x["left_pwm_permille"] or x["right_pwm_permille"]]
    assert [x["tel_ms"] for x in active] == list(range(on, off, 100))
    assert all(0 < x["left_pwm_permille"] <= 180 and -180 <= x["right_pwm_permille"] < 0
               for x in active)
    assert len(tel) == 1525 and sum(t >= off for t in tel) == 1233
    assert last["still"] == [33635, 33735] and last["counts"] == ["449", "-423"]
    assert all(x["state"] == "DISARMED" and not x["left_cps"] and not x["right_cps"]
               and [x["left_count"], x["right_count"]] == last["counts"]
               for x in (tel[t] for t in last["still"]))
    # K1 is a direct USB measurement. The joined TEL fields come from the status feed.
    voltage = [x for x in usb if x["boot"] == 2 and on <= x["ms"] < off]
    assert [x["ms"] for x in voltage] == list(range(on, off, 100))
    assert all(x["k1"] == "BOTH_HIGH" for x in voltage)
    matched = [x for x in usb if x.get("esp_boot") == trial["esp_boot"]
               and x.get("tel_ms", 0) >= on and "left_pwm_permille" in x]
    fields = ("left_pwm_permille", "right_pwm_permille", "left_cps", "right_cps", "left_count", "right_count")
    assert len(matched) == 1243 and all(x[k] == tel[x["tel_ms"]][k] for x in matched for k in fields)
    assert all(x["k1"] == "BOTH_LOW" and x["reason"] == "ESTOP_ACTIVE"
               and not any(x[k] for k in fields[:4]) for x in usb[-100:])
    print(f"STM32 output {off-on} ms, two stopped samples, no new PWM, both rails low")


if __name__ == "__main__":
    pc, trial, usb, tel = read_capture()
    check_output(trial, usb, tel, check_requests(pc, trial))
