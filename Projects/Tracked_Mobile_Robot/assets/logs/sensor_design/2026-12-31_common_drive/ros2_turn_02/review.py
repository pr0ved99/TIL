"""Reconcile the failed second turn using archived bytes only, with no ROS or robot."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402


def review(z, tmp):
    for name in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract("drive/" + name, tmp)
    usb, mon = replay(tmp / "drive")
    assert mon.issues == 1 and mon.problem == "missing CURRENT_ADC"
    assert z.open("drive/raw.bin").readline().find(b"CURRENT_ADC,seq=2773,") > 0
    assert usb[-1]["k1"] == "BOTH_LOW"
    rows = list(map(json.loads, z.open("drive/status.jsonl")))
    assert all(x["pair41"]["state"] == "MATCH" for x in rows[:100])
    assert not any(r["left_pwm"] or r["right_pwm"] for r in rows)
    for x in rows[:100] + rows[-100:]:
        assert x["reason"] == "ESTOP_ACTIVE" and x["k1"]["state"] == "BOTH_LOW"
        assert not x["left_cps"] and not x["right_cps"]
    assert all(x["pair41"]["state"] == "CANCEL" for x in rows[-100:])

    pc = list(map(json.loads, z.open("drive/turn.jsonl")))
    pair = tuple(pc[0]["boots"])
    hello, run, release = [x for x in pc if "sent" in x]
    assert hello["sent"] == "HELLO" and run["sent"].startswith("BV,DV1_RUN,")
    assert release["sent"] == f"BV,RELEASE,b={pair[0]},s=1,q=2,sel=1"
    assert [x["twist"] for x in pc if "twist" in x] == [[0.0] * 6]
    assert pc[-1]["error"] == "ValueError('control changed')"
    status, ready, later, waiting = [x for x in pc if "received" in x]
    assert (
        pc.index(ready)
        < pc.index(run)
        < pc.index(later)
        < pc.index(waiting)
        < pc.index(release)
    )
    for row, view in ((status, ready), (later, waiting)):
        s, v = row["received"], view["received"]
        assert s["state"] == "DISARMED" and s["k1"]["state"] == "BOTH_HIGH"
        assert (s["boot_id"], s["pair41"]["stm"]) == (v["boot"], v["stm"]) == pair
        assert (v["kind"], v["session"], v["phase"]) == ("pv_state", 1, "WAIT")
        assert v["fresh"] and v["drive"] and v["dv1"]
        assert not any(v[k] for k in ("owner", "sel", "left", "right", "lc", "rc"))
    assert ready["received"]["k44"] == 1 and ",q=1,k=1," in run["sent"]
    assert waiting["received"]["k44"] == 0 and waiting["received"]["wait44"]
    assert (run["ms"], waiting["ms"], release["ms"]) == (189, 198, 199)

    h = History()
    for line in z.open("drive/wire.jsonl"):
        consume(h, json.loads(line))
    assert h.errors == 1 and h.missing == h.before_start
    ((key, trial),) = h.trials.items()
    assert (
        trial == json.loads(z.read(f"drive/trial-{key}.json")) and not trial["wifi_gap"]
    )
    assert (trial["esp_boot"], trial["stm_boot"]) == pair
    trace = [r for r in h.rows if (r["esp_boot"], r["stm_boot"]) == pair]
    assert trace and not any(
        r["left_pwm_permille"] or r["right_pwm_permille"] or r["state"] == "ARMED"
        for r in trace
    )
    begin, off, result, stopped = trial["events"]
    assert begin["dv1"] == "BEGIN" and begin["owner"] == "ros2"
    assert begin["esp_rx_ms"] - later["received"]["uptime_ms"] == 11
    assert off["kind"] == "A" and off["state"] == "OUTPUT_OFF"
    assert stopped["kind"] == "E" and stopped["state"] == "STOPPED"
    for reply in (off, stopped):
        assert reply["tx"] == begin["tx"] and reply["end_reason"] == "FAULT"
        assert reply["accepted_seq"] == reply["applied_seq"] == 0
    (raw,) = [track183(x) for x in z.open("drive/raw.bin") if x.startswith(b"TRK183,")]
    assert raw == trial["stm_result"] and raw["gd_reason"] == "cancel"
    assert result["gd_base"] == raw["gd_base"] == begin["tx"]
    assert raw["gd_on"] == raw["gd_off"] == raw["gd_updates"] == 0
    print("USB/status/TEL", len(usb), len(rows), len(h.rows), "trial", key)
    print("PC RUN/WAIT/RELEASE (ms)", run["ms"], waiting["ms"], release["ms"])
    print("ESP status/BEGIN (ms)", later["received"]["uptime_ms"], begin["esp_rx_ms"])
    print("SET 0, PWM 0/0,", raw["gd_reason"], stopped["state"], stopped["end_reason"])


if __name__ == "__main__":
    with ZipFile(HERE / "capture.zip") as archive, TemporaryDirectory() as folder:
        review(archive, Path(folder))
