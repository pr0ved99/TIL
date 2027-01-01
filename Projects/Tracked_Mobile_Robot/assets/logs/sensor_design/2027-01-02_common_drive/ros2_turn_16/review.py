"""Replay the D-key start failure locally. No ROS, device or network connection."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "05_ROS2_Integration/bench/nav2_first_goal"))
sys.path.insert(0, str(ROOT / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay
from monitor_wifi183 import History, consume
import ros2_turn as turn

ARCHIVE = HERE / "capture.zip"
DIGEST = "37c36d6b7881b318eaa657da592bb9542e0aef65e33f9a12458ff451f6b3ab4f"


def check_pc(pc):
    first = pc[0]
    boots = tuple(first["boots"])
    assert boots == (2834647483, 2371486900)
    assert first["direction"] == "RIGHT" and first["seconds"] == 5
    assert first["plan"] == turn.turn_plan(5) and not first["drop_control"]
    sent = [e["sent"] for e in pc if "sent" in e]
    assert [s.split(",")[1] if "," in s else s for s in sent] == ["HELLO", "DV1_RUN", "RELEASE"]
    assert [e["twist"] for e in pc if "twist" in e] == [[0] * 6]
    assert "boards changed" in pc[-1]["error"] and not any(e.get("done") for e in pc)
    rx = [e["received"] for e in pc if "received" in e]
    statuses = [r for r in rx if r.get("source") == "STM_UART"]
    assert all((r["boot_id"], r["pair41"]["stm"]) == boots and r["state"] == "DISARMED"
               and r["pair41"]["state"] == "MATCH" for r in statuses)
    ages = [r["pair41"]["age_ms"] for r in statuses]
    assert ages == [44, 103, 163]
    assert {r["uptime_ms"] - r["pair41"]["age_ms"] for r in statuses} == {30195}
    assert {r["pair41"]["ms"] for r in statuses} == {33480}
    assert [(r["phase"], r["k44"]) for r in rx if r.get("kind") == "pv_state"] == [
        ("WAIT", 1), ("WAIT", 0), ("LINK_UNCONFIRMED", 0)]
    assert [(r["q"], r["accepted"]) for r in rx if r.get("kind") == "pv_ack"] == [(1, True)]
    end = rx[-1]
    assert end["reason"] == "begin_timeout" and end["state"] == "NONE"
    assert all(end[k] == 0 for k in ("stm", "control", "accepted", "applied", "left", "right"))
    assert [x["ms"] for x in pc if x.get("sent", "").startswith("BV,")] == [167, 237]
    assert [x["ms"] for x in pc if x.get("received", {}).get("source") == "STM_UART"] == [165, 185, 236]
    assert [x["ms"] for x in pc if x.get("received", {}).get("phase")] == [166, 186, 236]
    print("S41 ages (ESP ms)", ages, "RUN at 167, failure at 236, RELEASE at 237 (PC ms)")

    class Replay:
        def __init__(self):
            self.out = []
            self.frames = iter(rx)

        def recv(self):
            return json.dumps(next(self.frames))

        def send(self, wire):
            self.out.append(wire)

        def _exchange(self, yaw, *, linear=0.0):
            assert yaw == linear == 0
            return time.time_ns(), turn.ZERO

    ws = Replay()
    try:
        turn.execute(ws, boots, ws, lambda: True, lambda **kw: None, print, seconds=5)
    except turn.BeginTimeout as exc:
        assert str(exc) == "begin_timeout"
    else:
        raise AssertionError("the expired start must fail")
    assert ws.out == sent
    print("PC diagnosis: begin_timeout. Same HELLO, RUN and RELEASE. No SET.")
    return boots


def compare_start(path):
    """Project an earlier HTTP timestamp onto the zero sample, ignoring return latency."""
    with ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith("/turn.jsonl"))
        events = list(map(json.loads, z.open(name)))
        zero = next(e for e in events if "stamp" in e)
        assert not any(zero["twist"])
        view = next(e for e in events if e.get("received", {}).get("k44"))
        sample = next(e["received"] for e in reversed(events[:events.index(view)])
                      if e.get("received", {}).get("source") == "STM_UART")
        seconds = zero["stamp"] / 1e9
        stamp = lambda x: datetime.fromisoformat(x["local_time"]).timestamp()
        rows = map(json.loads, z.open(name.replace("turn.jsonl", "status.jsonl")))
        prev = next(r for r in reversed(list(rows)) if r["boot_id"] == sample["boot_id"]
                    and stamp(r) <= seconds)
        age = sample["pair41"]["age_ms"]
        origin = sample["uptime_ms"] - age
        estimated = prev["uptime_ms"] + 1000 * (seconds - stamp(prev)) - origin
        print(path.parent.name, "reported / estimated S41 age (ms)", age, round(estimated, 1))


def check_monitor(z, boots):
    h = History()
    ids = []
    for page in map(json.loads, z.open("drive/wire.jsonl")):
        consume(h, page)
        lines = page.get("body", "").splitlines()
        if lines and lines[0].startswith(f"W183,1,{boots[0]},"):
            for line in lines[1:]:
                assert line.split(",")[2] not in ("X", "DV", "WSSET")
                ids.append(int(line.split(",")[0]))
    assert ids == list(range(1, 6386)) and not h.trials
    tel = [r for r in h.rows if r["esp_boot"] == boots[0]]
    assert [r["tel_ms"] for r in tel] == list(range(3434, 163135, 100))
    assert all(r["left_pwm_permille"] == r["right_pwm_permille"] == 0 for r in tel)
    assert all(r["state"] != "ARMED" for r in tel)
    window = [r for r in tel if 32534 <= r["tel_ms"] <= 34534]
    assert len(window) == 21 and all(
        r["stm_boot"] == boots[1] and r["state"] == "DISARMED"
        and r["last_seq"] == 2677769573 and r["left_cps"] == r["right_cps"] == 0
        and (r["left_count"], r["right_count"]) == ("0", "1") for r in window)
    status = list(map(json.loads, z.open("drive/status.jsonl")))
    assert all(r["reason"] == "ESTOP_ACTIVE" and r["k1"]["state"] == "BOTH_LOW"
               and not any(r[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
               for r in status[-100:])
    print("New ESP boot: history / TEL / last 100 low", len(ids), len(tel), len(status[-100:]))
    print("Final J7 / J8 (uV)", *(status[-1]["k1"][k] for k in ("j7_uv", "j8_uv")))
    with TemporaryDirectory() as tmp:
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract("drive/" + name, tmp)
        rows, audit = replay(Path(tmp) / "drive")
    assert len(rows) == 2401 and audit.issues == 1 and audit.problem == "trailing partial USB record"
    assert not any(line.startswith(b"TRK183,") for line in z.open("drive/raw.bin"))
    print("USB rows / end of file", len(rows), audit.problem)


if __name__ == "__main__":
    assert sha256(ARCHIVE.read_bytes()).hexdigest() == DIGEST
    with ZipFile(ARCHIVE) as archive:
        check_monitor(archive, check_pc(list(map(json.loads, archive.open("drive/turn.jsonl")))))
    for n in range(11, 17):
        for path in HERE.parent.glob(f"ros2_*_{n}/capture.zip"):
            compare_start(path)
