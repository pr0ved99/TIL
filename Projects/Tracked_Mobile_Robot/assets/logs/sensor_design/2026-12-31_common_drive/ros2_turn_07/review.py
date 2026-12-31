"""Offline USB, Wi-Fi and operator evidence for the seventh ROS 2 turn."""
from datetime import datetime
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402


def check_pc(z):
    rows = list(map(json.loads, z.open("drive/turn.jsonl")))
    esp, stm = rows[0]["boots"]
    sent = [row["sent"] for row in rows if "sent" in row]
    assert len(sent) == 15 and sent[0] == "HELLO"
    assert sent[1] == f"BV,DV1_RUN,b={esp},s=1,q=1,k=1,v=WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w20500509774"
    for q, text in enumerate(sent[2:], 2):
        assert text.startswith(f"BV,DV1_SET,b={esp},s=1,q={q},k=")
        assert ",sel=1,l=500,r=-500,age=" in text
    rx = [r["received"] for r in rows if "received" in r]
    ack = [a for a in rx if a.get("kind") == "pv_ack"]
    assert [(a["boot"], a["session"], a["q"], a["accepted"]) for a in ack] == [
        (esp, 1, q, True) for q in range(1, 15)]
    off = next(i for i, row in enumerate(rows)
               if row.get("received", {}).get("state") == "OUTPUT_OFF")
    assert rows[off]["received"]["reason"] == "FAULT"
    assert not any("sent" in row for row in rows[off:])
    key_up, = [x.split()[0] for x in z.read("pc/operator.log").decode().splitlines()
               if x.endswith(" release")]
    up_ms = (datetime.fromisoformat(key_up) - datetime.fromisoformat(
        rows[0]["pressed"])).total_seconds() * 1000
    assert rows[off]["ms"] == 1167 < up_ms < rows[-1]["ms"]
    print("PC OUTPUT_OFF before button-up (approx ms)", round(up_ms - rows[off]["ms"], 1))
    last = rx[-1]
    assert (last["boot"], last["stm"], last["source"], last["control"]) == (esp, stm, "ros2", 1)
    assert (last["phase"], last["state"], last["reason"]) == ("LINK_ABORTED", "STOPPED", "FAULT")
    assert last["still"] == [16234, 16334] and last["tick"] == 16334
    assert not any(last[k] for k in ("left", "right", "lc", "rc"))
    assert not any(row.get("done") for row in rows) and "stop confirmed: FAULT" in rows[-1]["error"]
    return esp, stm, last


def check_wifi(z, esp, stm, last):
    history, ids, invalid = History(), [], []
    for page in map(json.loads, z.open("drive/wire.jsonl")):
        consume(history, page)
        lines = page.get("body", "").splitlines()
        invalid.extend(row for row in lines[1:] if ",X," in row)
        if lines and lines[0].startswith(f"W183,1,{esp},"):
            ids.extend(int(row.split(",")[0]) for row in lines[1:])
    assert invalid == ["37274,929922,X,rx", "22,855,X,gap"] and history.errors == 2
    assert history.missing == history.before_start == 34981
    assert ids == list(range(1, 9813))
    (key, trial), = history.trials.items()
    assert trial == json.loads(z.read(f"drive/trial-{key}.json"))
    assert (trial["esp_boot"], trial["stm_boot"], trial["wifi_gap"]) == (esp, stm, 0)
    events = trial["events"]
    assert not any(x.get("dv1") == "END" for x in events)
    sets = [x for x in events if x.get("dv1") == "SET"]
    assert [(s["target_seq"], s["targets"]) for s in sets] == [(i, [500, -500]) for i in range(1, 14)]
    replies = [x for x in events if x.get("dv1") == "FEEDBACK"]
    assert [x["reply_seq"] for x in replies] == list(range(1, 16))
    off, stop = replies[-2:]
    assert (off["state"], stop["state"]) == ("OUTPUT_OFF", "STOPPED")
    assert (sets[-1]["tx"], off["tx"], stop["tx"]) == (1930259508, 1930259507, 1930259507)
    for msg in (off, stop):
        assert msg["tx"] == sets[-2]["tx"] and msg["end_reason"] == "FAULT"
        assert (msg["accepted_seq"], msg["applied_seq"]) == (last["accepted"], last["applied"]) == (12, 8)
    print(key, "Wi-Fi records", len(ids), "terminal tx", stop["tx"], "no END")
    tel = [x for x in history.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)]
    return trial, tel

def check_stop(tel, result, last):
    pwm = [(x["tel_ms"], x["left_pwm_permille"], x["right_pwm_permille"]) for x in tel
           if x["left_pwm_permille"] or x["right_pwm_permille"]]
    assert pwm == [(t, 150, -150) for t in (15634, 15734, 15834)]
    cps = [(x["left_cps"], x["right_cps"]) for x in tel if 15734 <= x["tel_ms"] <= 15934]
    assert cps == [(240, -170), (70, -110), (0, -30)]
    assert [sum(axis) // 10 for axis in zip(*cps)] == [
        result["gd_last_l_count"], result["gd_last_r_count"]] == [31, -31]
    still = [x for x in tel if x["tel_ms"] in last["still"]]
    assert [x["tel_ms"] for x in still] == last["still"]
    for row in still:
        assert row["state"] == "DISARMED" and row["last_seq"] == 1930259507
        assert [row["left_count"], row["right_count"]] == last["counts"] == ["0", "-11"]
        assert not row["left_cps"] and not row["right_cps"]
    # Keep later encoder movement separate from the drive and the two still samples.
    later = [x for x in tel if x["tel_ms"] > last["still"][-1]
             and (x["left_cps"] or x["right_cps"])]
    assert all(x["reason"] == "ESTOP_ACTIVE" for x in later)
    assert (later[0]["tel_ms"], later[-1]["tel_ms"]) == (47234, 51734)
    assert (tel[-1]["left_count"], tel[-1]["right_count"]) == ("-181", "-13")
    after = [x for x in tel if x["tel_ms"] > result["gd_off"]]
    assert len(after) == 2308
    print("Output ms", result["gd_off"] - result["gd_on"], "still", last["still"],
          "zero PWM reports after off", len(after))


def usb_rows(z, folder):
    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract("drive/" + name, folder)
    return replay(folder / "drive")


def compare_start(tel, result, samples):
    # Compare cumulative encoder counts near 300 ms. The speed window can lag the position.
    for attempt, expected in ((5, (116, -102)), (6, (48, -55)), (7, (31, -31))):
        if attempt == 7:
            reports, on, usb, base = tel, result["gd_on"], samples, result["gd_base"]
        else:
            history = History()
            with ZipFile(HERE.parent / f"ros2_turn_{attempt:02d}" / "capture.zip") as prior:
                with TemporaryDirectory() as tmp:
                    usb, _ = usb_rows(prior, Path(tmp))
                for page in map(json.loads, prior.open("drive/wire.jsonl")):
                    consume(history, page)
            trial, = history.trials.values()
            on, base = trial["stm_result"]["gd_on"], trial["base"]
            reports = [x for x in history.rows if x["esp_boot"] == trial["esp_boot"]
                       and x["stm_boot"] == trial["stm_boot"]]
        start, = [x for x in reports if -2 <= x["tel_ms"] - on <= 0]
        early = [x for x in reports if 98 <= x["tel_ms"] - on <= 300]
        assert len(early) == 3
        assert all((x["left_pwm_permille"], x["right_pwm_permille"]) == (150, -150) for x in early)
        counts = [(int(x["left_count"]) - int(start["left_count"]),
                   int(x["right_count"]) - int(start["right_count"])) for x in early]
        assert counts[-1] == expected
        print("Turn", attempt, "ms, counts from baseline", list(zip(
            [x["tel_ms"] - on for x in early], counts)))
        # Back-to-back boots can have identical ticks. Match the TRK183 report first.
        boot, = {x["boot"] for x in usb if x.get("gd_base") == base}
        adc = [x for x in usb if x["boot"] == boot and -2 <= x["ms"] - on <= 300]
        assert [x["ms"] - on for x in adc] == [start["tel_ms"] - on] + [
            x["tel_ms"] - on for x in early]
        assert all(x["k1"] == "BOTH_HIGH" for x in adc)
        mv = [round(1000 * (adc[-1][k] - adc[0][k]), 1) for k in ("j3_v", "j4_v")]
        print("J8 V", round(adc[-1]["j8_v"], 4), "J3/J4 change mV", mv,
              "gyro ms and deg/s", adc[-1]["gyro_ms"] - on, round(adc[-1]["z_dps"], 2))


def review(z, folder):
    esp, stm, last = check_pc(z)
    trial, tel = check_wifi(z, esp, stm, last)
    samples, monitor = usb_rows(z, folder)
    assert (len(samples), monitor.issues, monitor.problem) == (2999, 3, "trailing partial USB record")
    assert all(s["issues"] == 2 for s in samples if s["boot"] == 2)
    raw = z.read("drive/raw.bin")
    assert raw.endswith(b"\nI")
    result, = [track183(line) for line in raw.splitlines(keepends=True) if line.startswith(b"TRK183,")]
    assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
    assert (result["gd_on"], result["gd_off"], result["gd_reason"], result["gd_updates"]) == (
        15536, 15836, "feedback", 0)
    check_stop(tel, result, last)
    compare_start(tel, result, samples)
    status = list(map(json.loads, z.open("drive/status.jsonl")))
    for row in status[:100] + status[-100:]:
        assert row["pair41"]["state"] == "MATCH" and row["reason"] == "ESTOP_ACTIVE"
        assert row["k1"]["state"] == "BOTH_LOW" and row["encoder_valid"]
        assert not any(row[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    print("USB rows", len(samples), "status rows", len(status), "last", status[-1]["local_time"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the evidence.")
    with ZipFile(HERE / "capture.zip") as capture, TemporaryDirectory() as tmp:
        review(capture, Path(tmp))
