"""Offline cross-check of the 23:03 DV1 trial. No serial device or HTTP request."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay
from monitor_wifi183 import History, consume


def check(z):
    web = json.loads(z.read("TMR_TRK183_1798639435577.json"))
    with TemporaryDirectory() as tmp:
        for member in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract(member, tmp)
        rows, monitor = replay(Path(tmp))
    assert len(rows) == 2997 and rows[0]["issues"] == rows[-1]["issues"] == 1
    assert monitor.issues == 2 and monitor.problem == "trailing partial USB record"
    assert z.read("raw.bin").endswith(b"CURRE")
    assert rows[-1]["k1"] == "BOTH_LOW"
    print("USB", len(rows), "rows, first and last partial records")

    h = History()
    with z.open("wire.jsonl") as fp:
        for line in fp:
            consume(h, json.loads(line))
    assert h.errors == 0 and h.missing == h.before_start
    trial, = h.trials.values()
    assert trial == json.loads(z.read("trial-965003288-1413167385-4155587498.json"))
    assert (trial["esp_boot"], trial["stm_boot"]) == (web["boot"], web["stm"])
    assert trial["dv1_begin"]["control"] == web["control"]
    assert trial["stm_result"] == monitor.ground_end
    assert trial["base"] == 4155587498 and len(h.rows) == 3029
    assert all(r["left_pwm_permille"] == r["right_pwm_permille"] == 0 for r in h.rows)
    assert h.rows[-1]["reason"] == "ESTOP_ACTIVE" and h.rows[-1]["k1"] == "BOTH_LOW"
    print("TEL", len(h.rows), "zero PWM, gap", h.missing-h.before_start)

    requests = [e for e in web["events"] if e["kind"] == "request"]
    accepted = [e["data"]["q"] for e in web["events"] if e["kind"] == "ack" and e["data"]["accepted"]]
    assert [e["data"]["q"] for e in requests] == [1, 2, 3, 4, 5]
    assert [e["data"]["op"] for e in requests] == ["DV1_RUN"] + ["DV1_SET"] * 4
    assert accepted == [1, 2, 3, 4] and not web["stopConfirmed"]
    assert web["result"] == "정지 미확인 · link_inputs"
    print("Browser send ms", [e["ms"] for e in requests], "ack q", accepted, web["result"])

    events = trial["events"]
    updates = [e for e in events if e.get("dv1") == "SET"]
    assert [(e["target_seq"],e["remaining_ms"]) for e in updates] == [(1,169),(2,151),(3,163)]
    assert all(e["targets"] == [500,-500] for e in updates)
    off, summary, stopped = events[-3:]
    assert off["state"] == "OUTPUT_OFF" and stopped["state"] == "STOPPED"
    assert all((e["end_reason"],e["accepted_seq"],e["applied_seq"]) ==
               ("TARGET_EXPIRED",3,0) for e in (off,stopped))
    assert summary["gd_reason"] == "target_expired" and summary["gd_on"] == summary["gd_updates"] == 0
    cancel, = (e["data"] for e in web["events"] if e["kind"] == "status"
               and e["data"]["pair41"]["state"] == "CANCEL")
    assert cancel["pair41"]["ms"] == summary["gd_end"] == 78775
    offer = cancel["uptime_ms"] - cancel["pair41"]["age_ms"]
    assert offer < off["esp_rx_ms"] < stopped["esp_rx_ms"]
    print("ESP ms, reconstructed S41", offer, "OUTPUT_OFF", off["esp_rx_ms"],
          "STOPPED", stopped["esp_rx_ms"], stopped["end_reason"])
    sample = [r for r in h.rows if r["esp_boot"] == web["boot"] and 78334 <= r["ms"] <= 79034]
    assert [r["ms"] for r in sample] == list(range(78334,79035,100))
    assert all(r["left_cps"] == r["right_cps"] == r["err"] == r["drop"] == 0
               and r["k1"] == "BOTH_HIGH" for r in sample)
    assert sample[-1]["last_seq"] == trial["base"] + 4095 != stopped["tx"]
    print("Last SET tx", stopped["tx"], "DISARM seq", sample[-1]["last_seq"])


if __name__ == "__main__":
    with ZipFile(HERE / "capture.zip") as archive:
        assert archive.testzip() is None
        check(archive)
