"""Replay DV1 PI run 5 from the archived USB, ESP32 and browser records."""
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay
from monitor_wifi183 import History, consume
from wifi183 import decode_page


def wireless(z, boot):
    history, errors, wire = History(), [], {}
    for line in z.open("wire.jsonl"):
        page = json.loads(line)
        before = history.errors
        consume(history, page)
        if history.errors != before:
            errors.append(history.problem)
        if page.get("body"):
            source, _, _, records = decode_page(page["body"])
            if source == boot:
                for idx, tick, msg in records:
                    assert wire.setdefault(idx, (tick, msg)) == (tick, msg)
    assert errors == ["#7749 X,rx"] and history.missing - history.before_start == 62
    assert list(wire) == list(range(63, 9232))
    assert not any(msg.startswith("X,") for _, msg in wire.values())
    trial, = history.trials.values()
    assert trial == json.loads(z.read("trial-3314699481-3809190157-1518444433.json"))
    tel = [r for r in history.rows if r["esp_boot"] == boot]
    return trial, tel, wire


def check_sensors(raw, wire):
    # The first STM boot starts above 134 s. Only the second covers these ticks.
    for tag, first in (("K1,seq=", 497), ("IMU_GYRO,rx_ms=", 237)):
        def block(lines):
            result = []
            for line in lines:
                if line.startswith(tag):
                    fields = dict(part.split("=", 1) for part in line.split(",")[1:])
                    if 49934 <= int(fields.get("ms", fields.get("rx_ms"))) < 53234:
                        result.append((int(fields["seq"]), line))
            return result
        usb = block(raw.decode("ascii", "replace").splitlines())
        assert usb == block(msg for _, msg in wire.values())
        assert [i for i, _ in usb] == [(first + i) % 256 if tag.startswith("IMU") else first + i
                                      for i in range(33)]
        print(tag, len(usb), "USB == ESP")


def check_exchange(events):
    ws, sent, fb = ([e for e in events if e.get("dv1") == tag]
                    for tag in ("WS_SET", "SET", "FEEDBACK"))
    assert [e["target_seq"] for e in ws if e["decision"] == "accepted"] == list(range(1, 41))
    assert [e["target_seq"] for e in sent] == list(range(1, 41))
    assert all(e["targets"] == [500, -500] for e in sent)
    assert [e["reply_seq"] for e in fb] == list(range(1, 53))
    acks = {e["tx"]: e for e in fb if e["kind"] == "A" and e["accepted_seq"]}
    assert list(acks) == [s["tx"] for s in sent[:-1]]
    for s in sent[:-1]:
        assert acks[s["tx"]]["accepted_seq"] == s["target_seq"]
    lag = [s["esp_rx_ms"] - w["ws_rx_ms"] for w, s in zip(ws, sent, strict=True)]
    replies = [acks[s["tx"]]["esp_rx_ms"] - s["esp_rx_ms"] for s in sent[:-1]]
    spacing = [b["esp_rx_ms"] - a["esp_rx_ms"] for a, b in zip(sent, sent[1:])]
    for label, times in (("WS to SET", lag), ("SET spacing", spacing), ("SET to ACK", replies)):
        print(label, len(times), "min/median/max ms", min(times), median(times), max(times))
    assert replies[15] == 25 and replies[36] == max(replies) == 43
    assert acks[sent[36]["tx"]]["applied_seq"] == 37
    off, stop = fb[-2:]
    assert (off["state"], stop["state"]) == ("OUTPUT_OFF", "STOPPED")
    assert off["esp_rx_ms"] - sent[-1]["esp_rx_ms"] == 1
    assert stop["esp_rx_ms"] - off["esp_rx_ms"] == 409
    for e in (off, stop):
        assert e["tx"] == sent[-2]["tx"] and e["end_reason"] == "TIME_LIMIT"
        assert (e["accepted_seq"], e["applied_seq"]) == (39, 38)


def review(z, tmp):
    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract(name, tmp)
    usb, monitor = replay(tmp)
    status = [json.loads(line) for line in z.open("status.jsonl")]
    web = json.loads(z.read("TMR_TRK183_1798651345754.json"))
    trial, tel, wire = wireless(z, web["boot"])
    assert len(usb) == 2905 and not monitor.issues and len(tel) == 2259
    assert (web["boot"], web["stm"], web["control"]) == (
        trial["esp_boot"], trial["stm_boot"], trial["dv1_begin"]["control"])
    assert web["initial"]["seconds"] == int(web["settings"]["seconds"]) == 2
    assert ",G,I,150,180,100,200,150,150,180,100,200,150,250,02,AUT,AUT," in trial["dv1_begin"]["wire"]
    end = monitor.ground_end
    assert end == trial["stm_result"]
    assert (end["gd_on"], end["gd_off"], end["gd_reason"], end["gd_updates"]) == (
        50634, 52634, "time", 17)
    check_sensors(z.read("raw.bin"), wire)
    check_exchange(trial["events"])
    active = [r for r in tel if r["left_pwm_permille"] or r["right_pwm_permille"]]
    assert [r["ms"] for r in active] == list(range(50634, 52634, 100))
    assert all(0 < r["left_pwm_permille"] <= 180 and -180 <= r["right_pwm_permille"] < 0
               for r in active)
    assert max(r["command_age_ms"] for r in active) == 53
    samples = [r for r in usb if r["boot"] == 2 and 497 <= r["seq"] <= 529]
    assert len(samples) == 33 and all(r["k1"] == "BOTH_HIGH" and r["imu"] == "OK" for r in samples)
    assert web["stopConfirmed"] and web["result"] == "STM32 TIME_LIMIT · 정지 확인"
    state = web["events"][-2]["data"]
    assert (state["phase"], state["state"], state["reason"]) == ("LINK_OK", "STOPPED", "TIME_LIMIT")
    assert state["still"] == [53036, 53136] and (state["accepted"], state["applied"]) == (39, 38)
    by_ms = {r["ms"]: r for r in tel}
    for tick in state["still"]:
        r = by_ms[tick]
        assert r["state"] == "DISARMED" and r["last_seq"] == trial["base"] + 39
        assert (int(r["left_count"]), int(r["right_count"])) == (794, -753)
        assert not any(r[k] for k in ("left_pwm_permille", "right_pwm_permille", "left_cps", "right_cps"))
    for r in status[:100] + status[-100:]:
        assert r["reason"] == "ESTOP_ACTIVE" and r["k1"]["state"] == "BOTH_LOW"
        assert r["pair41"]["state"] == "MATCH"
        assert not any(r[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    assert usb[-1]["k1"] == "BOTH_LOW"
    print(len(usb), "USB,", len(tel), "TEL on drive boot,", end["gd_off"] - end["gd_on"],
          "ms,", end["gd_updates"], "PWM updates,", web["result"], state["phase"])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python without -O to enable checks")
    with ZipFile(HERE / "capture.zip") as archive, TemporaryDirectory() as tmp:
        assert archive.testzip() is None
        review(archive, Path(tmp))
