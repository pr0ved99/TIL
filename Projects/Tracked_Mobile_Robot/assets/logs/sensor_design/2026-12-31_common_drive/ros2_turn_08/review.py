"""Check ROS 2 early cancellation against saved PC, ESP and STM evidence only."""
from datetime import datetime
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402


def pc_summary(z):
    rows = list(map(json.loads, z.open("drive/turn.jsonl")))
    esp, stm = rows[0]["boots"]
    assert rows[0]["seconds"] == 5 and rows[0]["plan"] == "WGIFR9Oj2MCZ89Oj2MCZ8F_F_3w50500508E30"
    key_up, = [s.split()[0] for s in z.read("pc/operator.log").decode().splitlines()
               if s.endswith(" release")]
    up_ms = (datetime.fromisoformat(key_up) - datetime.fromisoformat(
        rows[0]["pressed"])).total_seconds() * 1000
    sent = [row for row in rows if "sent" in row]
    responses = [row["received"] for row in rows if "received" in row]
    assert sent[0]["sent"] == "HELLO"
    assert sent[1]["sent"].startswith(f"BV,DV1_RUN,b={esp},s=1,q=1,")
    assert sent[1]["sent"].endswith(",v=" + rows[0]["plan"])
    for q, frame in enumerate(sent[2:-1], 2):
        assert frame["sent"].startswith(f"BV,DV1_SET,b={esp},s=1,q={q},k=")
        assert ",sel=1,l=500,r=-500,age=" in frame["sent"]
    q = len(sent) - 1
    assert q == 35 and sent[-1]["sent"] == f"BV,RELEASE,b={esp},s=1,q={q},sel=1"
    acks = [msg for msg in responses if msg.get("kind") == "pv_ack"]
    assert [(a["boot"], a["session"], a["q"], a["accepted"]) for a in acks] == [
        (esp, 1, i, True) for i in range(1, q+1)]
    end = responses[-1]
    assert (end["boot"], end["stm"], end["source"], end["control"]) == (esp, stm, "ros2", 1)
    assert end["state"] == "STOPPED" and end["still"][1] - end["still"][0] == 100
    assert not any(end[k] for k in ("left", "right", "lc", "rc"))
    assert (end["phase"], end["reason"], end["still"]) == ("LINK_OK", "RELEASE", [16436, 16536])
    assert not any(r.get("error") for r in rows)
    assert rows[-1] == {"ms": 3298, "done": True, "reason": "RELEASE", "applied": 33}
    assert not any("sent" in row for row in rows[rows.index(sent[-1]) + 1:])
    off = next(row for row in rows if row.get("received", {}).get("state") == "OUTPUT_OFF")
    assert off["received"]["reason"] == "RELEASE"
    ack_ms = [row["ms"] for row in rows if row.get("received", {}).get("kind") == "pv_ack"]
    assert sent[-2]["ms"] < ack_ms[-2] < up_ms < sent[-1]["ms"] < ack_ms[-1]
    assert ack_ms[-1] < off["ms"] < rows[-2]["ms"]
    print("PC release log minus button-up (approx ms)", round(sent[-1]["ms"] - up_ms, 1))
    print("Final state", end["phase"], end["state"], end["reason"], "still", end["still"])
    print("First off and final state after button-up (ms)", round(off["ms"] - up_ms, 1),
          round(rows[-2]["ms"] - up_ms, 1))
    return esp, stm, end


def review(z, folder):
    esp, stm, end = pc_summary(z)
    history = History()
    ids, invalid = [], []
    for page in map(json.loads, z.open("drive/wire.jsonl")):
        consume(history, page)
        wire = page.get("body", "").splitlines()
        invalid.extend(x for x in wire[1:] if ",X," in x)
        if wire and wire[0].startswith(f"W183,1,{esp},"):
            ids.extend(int(row.split(",")[0]) for row in wire[1:])
    assert invalid == ["30879,770358,X,rx"] and history.errors == 1
    assert history.before_start == history.missing == 28648
    (key, trial), = history.trials.items()
    assert trial == json.loads(z.read(f"drive/trial-{key}.json"))
    assert (trial["esp_boot"], trial["stm_boot"], trial["wifi_gap"]) == (esp, stm, 0)
    events = trial["events"]
    begin, = [ev for ev in events if ev.get("dv1") == "BEGIN"]
    assert begin["owner"] == "ros2" and ",G,I,150,180,100,200,150,150,180,100,200,150,250,05,AUT,AUT," in begin["wire"]
    commands = [ev for ev in events if ev.get("dv1") == "SET"]
    assert [x["target_seq"] for x in commands] == list(range(1, 34))
    assert all(ev["targets"] == [500, -500] for ev in commands)
    release, = [ev for ev in events if ev.get("dv1") == "END"]
    assert release["requested_end"] == "RELEASE"
    replies = [ev for ev in events if ev.get("dv1") == "FEEDBACK"]
    assert [r["reply_seq"] for r in replies] == list(range(1, 48))
    off, stop = replies[-2:]
    assert (off["state"], stop["state"]) == ("OUTPUT_OFF", "STOPPED")
    assert ids == list(range(1, ids[-1]+1)) and ids[-1] >= 683
    assert all(cmd["stream_id"] < release["stream_id"] for cmd in commands)
    assert release["stream_id"] < off["stream_id"] < stop["stream_id"]
    assert release["tx"] == commands[-1]["tx"] + 1 == off["tx"] == stop["tx"] == 1996993620
    assert end["accepted"] == end["applied"] == 33
    for ev in (off, stop):
        assert ev["end_reason"] == end["reason"]
        assert (ev["accepted_seq"], ev["applied_seq"]) == (end["accepted"], end["applied"])
    print("ESP END and feedback tx", release["tx"], off["tx"], stop["tx"])

    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract("drive/" + name, folder)
    samples, monitor = replay(folder / "drive")
    raw = z.read("drive/raw.bin")
    result, = [track183(line) for line in raw.splitlines(keepends=True) if line.startswith(b"TRK183,")]
    assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
    assert (result["gd_on"], result["gd_off"], result["gd_reason"], result["gd_updates"]) == (
        14236, 16066, "dv_end", 16)
    # The recorder reached its deadline mid-gyro line, after the last complete sample.
    assert len(samples) == 3000 and not any(s["issues"] for s in samples)
    assert monitor.issues == 1 and monitor.problem == "trailing partial USB record"
    assert raw.rsplit(b"\n", 1)[-1].startswith(b"IMU_GYRO,rx_ms=248489,")
    assert (result["gd_last_l_count"], result["gd_last_r_count"]) == (778, -685)
    tel = [x for x in history.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)]
    motion = [x for x in tel if x["left_pwm_permille"] or x["right_pwm_permille"]]
    assert [x["tel_ms"] for x in motion] == list(range(14236, 16066, 100))
    assert all(0 < x["left_pwm_permille"] <= 180 and -180 <= x["right_pwm_permille"] < 0
               for x in motion)
    # Reported positions include a nonzero initial count on the left.
    counts = [(int(x["left_count"]), int(x["right_count"])) for x in motion[:4]]
    assert counts == [(5, 0), (51, -36), (102, -70), (127, -89)]
    after = [x for x in tel if x["tel_ms"] > result["gd_off"]]
    assert len(after) == 2323
    assert all(not x["left_pwm_permille"] and not x["right_pwm_permille"] for x in after)
    assert (after[0]["tel_ms"], after[0]["left_cps"], after[0]["right_cps"]) == (16136, 500, -490)
    still = [x for x in after if x["tel_ms"] in end["still"]]
    assert [x["tel_ms"] for x in still] == end["still"]
    for x in still:
        assert x["state"] == "DISARMED" and x["last_seq"] == stop["tx"]
        assert [x["left_count"], x["right_count"]] == end["counts"] == ["779", "-689"]
        assert not any(x[k] for k in ("left_cps", "right_cps"))
    assert all(x["reason"] == "ESTOP_ACTIVE" for x in after if x["tel_ms"] > end["still"][-1]
               and (x["left_cps"] or x["right_cps"]))
    status = list(map(json.loads, z.open("drive/status.jsonl")))
    active = [x for x in status if x["boot_id"] == esp and 14236 <= x["stm_t_ms"] < 16066]
    assert len(active) == 12 and all(x["pair41"]["state"] == "STALE" for x in active)
    assert all(x["stm_connected"] and not x["stm_stale"] and x["k1"]["state"] == "BOTH_HIGH"
               and x["stm_age_ms"] < 300 and x["k1"]["age_ms"] < 300 for x in active)
    for x in status[:100] + status[-100:]:
        assert x["pair41"]["state"] == "MATCH" and x["reason"] == "ESTOP_ACTIVE"
        assert x["k1"]["state"] == "BOTH_LOW" and x["encoder_valid"]
        assert not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    print("Turn", key, "output ms", result["gd_off"] - result["gd_on"])
    print("ESP ms from END", off["esp_rx_ms"] - release["esp_rx_ms"], stop["esp_rx_ms"] - release["esp_rx_ms"])
    print("STM ms to still samples", [t - result["gd_off"] for t in end["still"]])
    print("USB", len(samples), monitor.issues, monitor.problem, "Wi-Fi", len(ids), "status", len(status))
    print("No PWM reactivation in", len(after), "reports, last PC sample", status[-1]["local_time"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the evidence.")
    with ZipFile(HERE / "capture.zip") as capture, TemporaryDirectory() as tmp:
        review(capture, Path(tmp))
