"""Reconcile ROS 2 turn 03 from the archived PC, USB and Wi-Fi streams only."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402


def locked(rows, state, esp, stm):
    assert len(rows) == 100
    for x in rows:
        assert (x["boot_id"], x["pair41"]["stm"], x["pair41"]["state"]) == (esp, stm, state)
        assert x["reason"] == "ESTOP_ACTIVE" and x["k1"]["state"] == "BOTH_LOW"
        assert not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))


def review(z, folder):
    for name in ("prior", "drive"):
        for f in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract(f"{name}/{f}", folder)
        usb, mon = replay(folder / name)
        rows = list(map(json.loads, z.open(f"{name}/status.jsonl")))
        assert usb[-1]["k1"] == "BOTH_LOW"
        print(name, "USB/status", len(usb), len(rows), "issues", mon.issues, mon.problem)
        if name == "prior":
            assert not mon.issues
            locked(rows[-100:], "CANCEL", 2638658455, 4215440655)
    assert mon.issues == 1 and mon.problem == "K1 frame"
    raw = z.read("drive/raw.bin").splitlines(keepends=True)
    assert any(x.startswith(b"K1,seq=890,") and b",IMU_PKT," in x for x in raw)
    assert next(x["pc_time"] for x in usb if x["issues"])[11:19] == "04:36:42"
    locked(rows[:100], "MATCH", 237526143, 2461381574)
    locked(rows[-100:], "MATCH", 4219453710, 1285982297)

    pc = list(map(json.loads, z.open("drive/turn.jsonl")))
    esp, stm = pc[0]["boots"]
    assert (esp, stm) == (4090611525, 4271636778)
    sent = [x for x in pc if "sent" in x]
    assert len(sent) == 40 and sent[0]["sent"] == "HELLO"
    assert sent[1]["sent"].startswith("BV,DV1_RUN,") and sent[1]["ms"] == 129
    assert sent[2]["ms"] == 198 and all(x["sent"].startswith("BV,DV1_SET,") for x in sent[2:-1])
    assert [x["twist"] for x in pc if "twist" in x] == [[0.] * 6] + [[0.] * 5 + [-.39]] * 37
    incoming = [(x["ms"], x["received"]) for x in pc if "received" in x]
    ack = [(ms, r) for ms, r in incoming if r.get("kind") == "pv_ack"]
    assert ack[0][0] == 196 and [r["q"] for _, r in ack if r["accepted"]] == list(range(1, 39))
    assert [ms for ms, r in incoming if r.get("phase") == "WAIT"] == [128]
    arm = next(r for _, r in incoming if r.get("state") == "ARMED")
    assert arm["encoder_arm_valid"] and (arm["stm_t_ms"], arm["encoder_t_ms"]) == (20342, 20337)
    ms, view = incoming[-1]
    assert (ms, view["phase"], view["state"], view["reason"]) == (
        2787, "LINK_UNCONFIRMED", "OUTPUT_OFF", "link_inputs"
    )
    assert view["tick"] == 22842 and view["still"] == [0, 22842]
    assert pc[-2] == {"ms": ms, "sent": f"BV,RELEASE,b={esp},s=1,q=39,sel=1"}
    assert pc[-1]["error"] == "ValueError('link_inputs')"

    history = History()
    ids = []
    for item in map(json.loads, z.open("drive/wire.jsonl")):
        errors = history.errors
        consume(history, item)
        if history.errors != errors:
            assert item["at"][11:19] == "04:39:05" and "5697,139721,X,rx" in item["body"]
        if item.get("body", "").startswith(f"W183,1,{esp},"):
            for line in item["body"].splitlines()[1:]:
                number = int(line.split(",", 1)[0])
                if 668 <= number <= 918:
                    ids.append(number)
    assert ids == list(range(668, 919))
    assert history.errors == 1 and history.missing == 58 + 205
    ((key, trial),) = history.trials.items()
    assert trial == json.loads(z.read(f"drive/trial-{key}.json"))
    assert (trial["esp_boot"], trial["stm_boot"], trial["wifi_gap"]) == (esp, stm, 58)
    events = trial["events"]
    base = events[0]["tx"]
    assert events[0]["stream_id"] == 668 and events[0]["owner"] == "ros2"
    assert arm["encoder_arm_seq"] == base + 1
    ws = [x for x in events if x.get("dv1") == "WS_SET"]
    sets = [x for x in events if x.get("dv1") == "SET"]
    assert len(ws) == len(sets) == 37 and all(x["decision"] == "accepted" for x in ws)
    assert [x["target_seq"] for x in sets if x["targets"] == [500, -500]] == list(range(1, 38))
    assert any(x.get("accepted_seq") == 1 for x in events)
    reply = [x for x in events if x.get("dv1") == "FEEDBACK"]
    assert [x["reply_seq"] for x in reply] == list(range(1, 51))
    off, stopped = reply[-2:]
    assert [(x["stream_id"], x["state"]) for x in (off, stopped)] == [
        (896, "OUTPUT_OFF"), (914, "STOPPED")
    ]
    for x in (off, stopped):
        assert x["tx"] == base + 36 and x["end_reason"] == "TIME_LIMIT"
        assert (x["accepted_seq"], x["applied_seq"]) == (36, 35)
    (result,) = [track183(x) for x in raw if x.startswith(b"TRK183,")]
    assert result == trial["stm_result"] and result["gd_base"] == base
    start, end = result["gd_on"], result["gd_off"]
    assert (start, end, result["gd_reason"], result["gd_updates"]) == (20842, 22842, "time", 17)
    moving = [x for x in history.rows if x["left_pwm_permille"] or x["right_pwm_permille"]]
    assert [x["tel_ms"] for x in moving] == list(range(start, end, 100))
    assert all((x["esp_boot"], x["stm_boot"]) == (esp, stm)
               and 0 < x["left_pwm_permille"] <= 180 and -180 <= x["right_pwm_permille"] < 0
               for x in moving)
    for field, bounds in (("left_pwm_permille", (150, 179)), ("right_pwm_permille", (-174, -150))):
        values = [x[field] for x in moving]
        assert (min(values), max(values)) == bounds
    assert all(x["k1"]["j8_uv"] < 50000 and not x["left_pwm"] and not x["right_pwm"]
               for x in rows if x["boot_id"] == 4219453710)
    tel = {x["stream_id"]: x for x in history.rows if x["esp_boot"] == esp}
    assert tel[677]["last_seq"] == base + 1 and tel[677]["tel_ms"] == arm["stm_t_ms"]
    first = tel[895]
    assert (first["state"], first["tel_ms"], first["encoder_ms"]) == ("DISARMED", end, end - 2)
    assert (first["left_cps"], first["right_cps"], first["last_seq"]) == (514, -445, base + 36)
    assert off["esp_rx_ms"] - first["esp_rx_ms"] == 10
    assert stopped["esp_rx_ms"] - off["esp_rx_ms"] == 398
    assert tel[901]["pair"] == "CANCEL" and tel[901]["last_seq"] == base + 4095
    for x in (tel[913], tel[918]):
        assert x["left_cps"] == x["right_cps"] == 0 and x["last_seq"] == base + 4095
        assert (x["left_count"], x["right_count"]) == ("894", "-834")
    assert tel[918]["tel_ms"] - tel[913]["tel_ms"] == 100
    assert any(x["boot_id"] == esp and x["k1"]["state"] == "BOTH_LOW"
               and x["reason"] == "ESTOP_ACTIVE" and x["pair41"]["state"] == "CANCEL" for x in rows)
    print(key, "SET", len(sets), "accepted/applied seq", off["accepted_seq"], off["applied_seq"])
    print("PWM ms", end - start, "ESP TEL/OFF/STOPPED ms", first["esp_rx_ms"],
          off["esp_rx_ms"], stopped["esp_rx_ms"], view["phase"], view["reason"])


if __name__ == "__main__":
    with ZipFile(HERE / "capture.zip") as archive, TemporaryDirectory() as tmp:
        review(archive, Path(tmp))
