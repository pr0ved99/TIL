"""Read the archived PC, ESP and STM32 logs without connecting to any device."""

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


def review(z, tmp):
    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract("drive/" + name, tmp)
    usb, mon = replay(tmp / "drive")
    assert mon.issues == 1 and mon.problem == "trailing partial USB record"
    rows = [json.loads(x) for x in z.open("drive/status.jsonl")]
    assert all(x["pair41"]["state"] == "MATCH" for x in rows[:100])
    for row in rows[:100] + rows[-100:]:
        assert row["reason"] == "ESTOP_ACTIVE" and row["k1"]["state"] == "BOTH_LOW"
        assert not any(
            row[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps")
        )
    assert usb[-1]["k1"] == "BOTH_LOW"

    pc = [json.loads(x) for x in z.open("drive/turn.jsonl")]
    hello, run, speed, release = [x["sent"] for x in pc if "sent" in x]
    assert hello == "HELLO" and run.startswith("BV,DV1_RUN,") and ",q=1," in run
    assert speed.endswith(",q=2,k=2,sel=1,l=500,r=-500,age=1")
    assert release.startswith("BV,RELEASE,") and release.endswith(",q=3,sel=1")
    assert [x["twist"] for x in pc if "twist" in x] == [[0.0] * 6, [0.0] * 5 + [-0.39]]
    acks = [x for x in pc if x.get("received", {}).get("kind") == "pv_ack"]
    assert [(x["received"]["q"], x["received"]["accepted"]) for x in acks] == [
        (1, True),
        (2, False),
    ]
    assert pc.index(acks[-1]) < next(
        i for i, x in enumerate(pc) if x.get("sent") == release
    )
    h = History()
    for line in z.open("drive/wire.jsonl"):
        consume(h, json.loads(line))
    assert h.errors == 2 and h.missing == h.before_start
    ((key, trial),) = h.trials.items()
    assert (
        trial == json.loads(z.read(f"drive/trial-{key}.json")) and not trial["wifi_gap"]
    )
    pair = trial["esp_boot"], trial["stm_boot"]
    assert tuple(pc[0]["boots"]) == pair
    trace = [r for r in h.rows if (r["esp_boot"], r["stm_boot"]) == pair]
    assert not any(r["left_pwm_permille"] or r["right_pwm_permille"] for r in trace)
    begin, ack, rejected, off, result, stopped = trial["events"]
    assert begin["dv1"] == "BEGIN" and begin["owner"] == "ros2"
    assert ack["kind"] == "A" and ack["tx"] == begin["tx"]
    assert rejected["dv1"] == "WS_SET" and rejected["decision"] == "owner"
    assert rejected["q"] == 2 and rejected["target_seq"] == 0
    assert off["state"] == "OUTPUT_OFF" and stopped["state"] == "STOPPED"
    assert (
        stopped["end_reason"] == "FAULT"
        and stopped["accepted_seq"] == stopped["applied_seq"] == 0
    )
    (tel,) = [
        r for r in trace if ack["stream_id"] < r["stream_id"] < rejected["stream_id"]
    ]
    assert tel["state"] == "ARMED" and tel["last_seq"] == begin["tx"]
    assert tel["encoder_valid"] and not tel["left_cps"] and not tel["right_cps"]
    # Subtract times only within each board's clock. The compact log omits the arm tag.
    accepted_ms = tel["tel_ms"] - tel["command_age_ms"]
    assert (tel["encoder_ms"], accepted_ms, tel["tel_ms"]) == (25929, 25932, 25934)
    assert (
        rejected["ws_rx_ms"] - ack["esp_rx_ms"],
        rejected["ws_rx_ms"] - tel["esp_rx_ms"],
    ) == (36, 3)
    (raw,) = [track183(x) for x in z.open("drive/raw.bin") if x.startswith(b"TRK183,")]
    assert raw == trial["stm_result"] and raw["gd_reason"] == "cancel"
    assert raw["gd_on"] == raw["gd_off"] == raw["gd_updates"] == 0
    assert result["gd_base"] == raw["gd_base"] == begin["tx"]
    print("USB/status/TEL", len(usb), len(rows), len(h.rows), "trial", key)
    print("STM encoder/BEGIN/TEL", tel["encoder_ms"], accepted_ms, tel["tel_ms"])
    print("ESP ACK/TEL/SET", ack["esp_rx_ms"], tel["esp_rx_ms"], rejected["ws_rx_ms"])
    print(
        rejected["decision"],
        raw["gd_reason"],
        stopped["state"],
        stopped["end_reason"],
        "PWM 0/0",
    )


if __name__ == "__main__":
    with ZipFile(HERE / "capture.zip") as archive, TemporaryDirectory() as folder:
        review(archive, Path(folder))
