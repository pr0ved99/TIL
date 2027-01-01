"""Replay DV1 12 from local USB, ESP32 and PC records. No I/O to a robot."""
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

SHA256 = "843efc7f632118076bae92aabe3a970428801b152b9708dcf94ae9e7ac9375ad"


def review():
    path = HERE / "capture.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA256
    with ZipFile(path) as archive, TemporaryDirectory() as temp:
        pc = list(map(json.loads, archive.open("drive/turn.jsonl")))
        esp, stm = pc[0]["boots"]
        assert (esp, stm) == (1629111354, 605254996)
        assert pc[0]["direction"] == "RIGHT" and pc[0]["seconds"] == 2
        history, ids = History(), []
        for page in map(json.loads, archive.open("drive/wire.jsonl")):
            consume(history, page)
            lines = page.get("body", "").splitlines()
            if lines and lines[0].startswith(f"W183,1,{esp},"):
                assert not any(",X," in row for row in lines[1:])
                ids.extend(int(row.split(",")[0]) for row in lines[1:])
        assert ids == list(range(1, 6433))
        assert history.errors == 1 and history.problem == "#52097 X,rx"
        (trial,) = history.trials.values()
        assert [trial["esp_boot"], trial["stm_boot"]] == [esp, stm]
        assert trial == json.loads(archive.read(f'drive/trial-{esp}-{stm}-{trial["base"]}.json'))
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            archive.extract("drive/" + name, temp)
        status_tail = list(map(json.loads, archive.open("drive/status.jsonl")))[-100:]
        usb, audit = replay(Path(temp) / "drive")
        (result,) = [track183(line) for line in archive.open("drive/raw.bin")
                     if line.startswith(b"TRK183,")]
        assert archive.read("drive/raw.bin").endswith(b"K1,seq=1605,ms=160742,va")

    assert len(usb) == 2019 and audit.issues == 1 and audit.problem == "trailing partial USB record"
    assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
    on, off = result["gd_on"], result["gd_off"]
    assert (on, off, result["gd_reason"], result["gd_updates"]) == (47742, 49742, "time", 17)
    sent = [r["sent"] for r in pc if "sent" in r]
    assert len(sent) == 42 and sent[0] == "HELLO"
    assert sent[1].startswith("BV,DV1_RUN,") and sent[1].endswith(",v=WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774")
    assert all(s.startswith(f"BV,DV1_SET,b={esp},s=1,q={q},") and ",sel=1,l=500,r=-500,age=" in s
               for q, s in enumerate(sent[2:-1], 2))
    assert sent[-1] == f"BV,RELEASE,b={esp},s=1,q=41,sel=1"
    rx = [(r["ms"], r["received"]) for r in pc if "received" in r]
    acks = [(ms, x) for ms, x in rx if x.get("kind") == "pv_ack"]
    assert [x["q"] for _, x in acks] == list(range(1, 42))
    assert all(x["accepted"] is (x["q"] < 40) and x["boot"] == esp and x["session"] == 1
               for _, x in acks)
    first_ms, first = next((ms, x) for ms, x in rx if x.get("phase") == "LINK_STOP")
    end_ms, end = rx[-1]
    assert (acks[-2][0], first_ms, acks[-1][0], end_ms) == (2973, 2974, 3043, 3364)
    assert (first["state"], end["phase"], end["state"]) == ("OUTPUT_OFF", "LINK_OK", "STOPPED")
    assert pc[-2]["rejected_set"] == 40 and pc[-2]["rejected_release"] == 41
    assert pc[-1]["done"] and pc[-1]["reason"] == "TIME_LIMIT"
    assert all(x["reason"] == "TIME_LIMIT" and x["source"] == "ros2" and x["fresh"]
               and (x["boot"], x["stm"], x["control"]) == (esp, stm, trial["dv1_begin"]["control"])
               and x["session"] == x["owner"] == 1 and (x["accepted"], x["applied"]) == (38, 36)
               for _, x in rx if x.get("phase") in ("LINK_STOP", "LINK_OK"))
    assert not any(end[k] for k in ("left", "right", "lc", "rc"))
    status = [x for _, x in rx if x.get("source") == "STM_UART"]
    assert sum(x["pair41"]["state"] == "STALE" for x in status) == 41
    assert all(not x["stm_stale"] and x["stm_age_ms"] <= 101 and x["k1"]["age_ms"] <= 97 for x in status)

    events = trial["events"]
    targets = [x for x in events if x.get("dv1") == "SET"]
    assert [x["target_seq"] for x in targets] == list(range(1, 39))
    assert all(x["targets"] == [500, -500] for x in targets)
    web = [x for x in events if x.get("dv1") == "WS_SET"]
    assert [x["q"] for x in web] == list(range(2, 41))
    assert [x["decision"] for x in web] == ["accepted"] * 38 + ["owner"]
    assert web[-1]["target_seq"] == 0
    stopped = [x for x in events if x.get("dv1") == "FEEDBACK"][-2:]
    assert [x["state"] for x in stopped] == ["OUTPUT_OFF", "STOPPED"]
    assert all(x["end_reason"] == "TIME_LIMIT" and x["control"] == end["control"]
               and x["tx"] == trial["base"] + 38 and x["applied_seq"] == 36 for x in stopped)
    assert web[-1]["ws_rx_ms"] - stopped[0]["esp_rx_ms"] == 29

    tel = {x["tel_ms"]: x for x in history.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)}
    active = [x for ms, x in tel.items() if on <= ms < off]
    assert len(active) == 20 and all(0 < x["left_pwm_permille"] <= 180 and
                                    -180 <= x["right_pwm_permille"] < 0 for x in active)
    after = [x for ms, x in tel.items() if ms >= off]
    assert len(after) == 1109 and not any(x["left_pwm_permille"] or x["right_pwm_permille"] for x in after)
    assert end["still"] == [off + 300, off + 400] and end["counts"] == ["873", "-720"]
    quiet = [tel[ms] for ms in end["still"]]
    assert all(x["state"] == "DISARMED" and not x["left_cps"] and not x["right_cps"]
               and [x["left_count"], x["right_count"]] == end["counts"] for x in quiet)

    # USB rows can repeat a radio sample. Join by the sample timestamp, never PC wall time.
    matched = [x for x in usb if x.get("esp_boot") == esp and x.get("tel_ms", 0) >= on
               and "left_pwm_permille" in x]
    fields = ("left_pwm_permille", "right_pwm_permille", "left_cps", "right_cps", "left_count", "right_count")
    assert len(matched) == 1124 and all(x[k] == tel[x["tel_ms"]][k] for x in matched for k in fields)
    assert all(x["k1"] == "BOTH_LOW" for x in usb[-100:])
    joined_tail = [x for x in usb[-100:] if "reason" in x]
    assert len(joined_tail) == 95 and all(x["reason"] == "ESTOP_ACTIVE"
               and not any(x[k] for k in fields[:4]) for x in joined_tail)
    assert len(status_tail) == 100 and all(x["reason"] == "ESTOP_ACTIVE"
               and x["k1"]["state"] == "BOTH_LOW" and x["pair41"]["state"] == "MATCH"
               and not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
               for x in status_tail)
    print(f"PWM {off-on} ms / {result['gd_updates']} updates, 38/39 SET, q40 and q41 rejected")
    print(f"PC reject {acks[-2][0]} ms, LINK_STOP {first_ms} ms, LINK_OK {end_ms} ms")
    print("STOPPED", end["reason"], end["still"], end["counts"], "post-off rows", len(after))
    print("USB", len(usb), "status joins", len(matched), audit.problem, "previous boot", history.problem)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the evidence.")
    review()
