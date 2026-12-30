"""Read the three archived channels only. Never infer LINK_OK from the UART."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402


def review(z, folder):
    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract("drive/" + name, folder)
    samples, monitor = replay(folder / "drive")
    assert (len(samples), monitor.issues, monitor.problem) == (2084, 1, "missing CURRENT_ADC")
    assert samples[0]["issues"] == 1 and samples[0]["seq"] == 3406
    status = list(map(json.loads, z.open("drive/status.jsonl")))
    assert len(status) == 1361
    for x in status[:100] + status[-100:]:
        assert x["pair41"]["state"] == "MATCH" and x["reason"] == "ESTOP_ACTIVE"
        assert x["k1"]["state"] == "BOTH_LOW" and x["encoder_valid"]
        assert not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))

    pc = list(map(json.loads, z.open("drive/turn.jsonl")))
    esp, stm = pc[0]["boots"]
    sent = [x["sent"] for x in pc if "sent" in x]
    assert len(sent) == 41 and sent[0] == "HELLO" and sent[1].startswith("BV,DV1_RUN,")
    assert all(x.startswith(f"BV,DV1_SET,b={esp},s=1,q={q},") and ",l=500,r=-500," in x
               for q, x in enumerate(sent[2:], 2))
    received = [x["received"] for x in pc if "received" in x]
    acks = [x for x in received if x.get("kind") == "pv_ack"]
    assert [(x["q"], x["accepted"]) for x in acks] == [(q, q < 40) for q in range(1, 41)]
    stop, reject = received[-2:]
    assert (stop["phase"], stop["state"], stop["reason"]) == ("LINK_STOP", "OUTPUT_OFF", "TIME_LIMIT")
    assert reject == acks[-1] and pc[-1]["error"] == "ValueError('rejected or unordered acknowledgement')"
    assert not any(x.get("phase") == "LINK_OK" for x in received)

    history, ids, bad = History(), [], []
    for page in map(json.loads, z.open("drive/wire.jsonl")):
        consume(history, page)
        body = page.get("body", "")
        bad.extend(line for line in body.splitlines() if ",X," in line)
        if body.startswith(f"W183,1,{esp},"):
            ids.extend(int(line.split(",")[0]) for line in body.splitlines()[1:])
    assert bad == ["9386,234705,X,rx", "9387,235201,X,rx", "21,854,X,gap"]
    assert history.errors == 3 and history.missing == history.before_start == 5842
    assert [i for i in ids if 533 <= i <= 781] == list(range(533, 782))
    ((key, trial),) = history.trials.items()
    assert trial == json.loads(z.read(f"drive/trial-{key}.json"))
    assert (trial["esp_boot"], trial["stm_boot"], trial["wifi_gap"]) == (esp, stm, 0)
    events = trial["events"]
    assert events[0]["owner"] == "ros2" and events[0]["stream_id"] == 533
    ws = [x for x in events if x.get("dv1") == "WS_SET"]
    sets = [x for x in events if x.get("dv1") == "SET"]
    assert [(x["q"], x["decision"]) for x in ws] == [
        (q, "accepted" if q < 40 else "owner") for q in range(2, 41)]
    assert len(sets) == 38 and [x["target_seq"] for x in sets if x["targets"] == [500, -500]] == list(range(1, 39))
    replies = [x for x in events if x.get("dv1") == "FEEDBACK"]
    assert [x["reply_seq"] for x in replies] == list(range(1, 52))
    off, stopped = replies[-2:]
    assert (off["state"], stopped["state"]) == ("OUTPUT_OFF", "STOPPED")
    for r in (off, stopped):
        assert (r["tx"], r["end_reason"]) == (trial["base"] + 37, "TIME_LIMIT")
        assert (r["accepted_seq"], r["applied_seq"]) == (37, 36)

    raw = z.read("drive/raw.bin").splitlines(keepends=True)
    (result,) = [track183(l) for l in raw if l.startswith(b"TRK183,")]
    assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
    assert (result["gd_on"], result["gd_off"], result["gd_reason"]) == (17234, 19234, "time")
    tel = {x["stream_id"]: x for x in history.rows if x["esp_boot"] == esp and x["stm_boot"] == stm}
    first = next(x for x in tel.values() if x["stream_id"] > off["stream_id"] and x["state"] == "DISARMED")
    assert (off["stream_id"], ws[-1]["stream_id"], first["stream_id"], stopped["stream_id"]) == (761, 766, 768, 777)
    assert tel[762]["state"] == "ARMED" and tel[762]["encoder_ms"] == 19232
    assert ws[-1]["esp_rx_ms"] - off["esp_rx_ms"] == 58
    assert first["esp_rx_ms"] - off["esp_rx_ms"] == 122
    assert stopped["esp_rx_ms"] - off["esp_rx_ms"] == 330
    for x in (tel[776], tel[781]):
        assert x["state"] == "DISARMED" and x["last_seq"] == off["tx"]
        assert x["left_cps"] == x["right_cps"] == x["left_pwm_permille"] == x["right_pwm_permille"] == 0
        assert (x["left_count"], x["right_count"]) == ("883", "-821")
    assert tel[781]["tel_ms"] - tel[776]["tel_ms"] == 100
    print(key, "PWM ms", result["gd_off"] - result["gd_on"], "SET accepted on ESP", len(sets))
    print("ESP ms OFF / rejected SET / DISARMED / STOPPED / second still",
          off["esp_rx_ms"], ws[-1]["esp_rx_ms"], first["esp_rx_ms"], stopped["esp_rx_ms"], tel[781]["esp_rx_ms"])
    print("PC stopped at", stop["phase"], "without LINK_OK")


if __name__ == "__main__":
    with ZipFile(HERE / "capture.zip") as archive, TemporaryDirectory() as tmp:
        review(archive, Path(tmp))
