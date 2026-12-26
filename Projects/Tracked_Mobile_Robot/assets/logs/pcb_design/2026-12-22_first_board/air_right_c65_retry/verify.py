"""Check this browser export against the same boot's later HTTP replies, offline."""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import json
import sys

if not __debug__:
    sys.exit("Run without -O")
here = Path(__file__).resolve().parent
for line in (here / "SHA256SUMS").read_text().splitlines():
    digest, path = line.split()
    assert sha256((here / path).read_bytes()).hexdigest() == digest, path

trial = json.loads((here / "TMR_C48_1798303367542.json").read_bytes())
assert (trial["schema"], trial["side"], trial["boot"], trial["session"]) == (48, "R", 413299786, 2)
events = trial["events"]
assert len(events) == 213 and all(a["ms"] <= b["ms"] for a, b in zip(events, events[1:]))
assert events[-1] == {"event": "end", "ms": 6452, "text": "완료 · 정지 확인"}
assert trial["result"] == events[-1]["text"]
messages = [e for e in events if e["event"] != "state"][:-1]
assert len(messages) == 104
for q, (sent, ack) in enumerate(zip(messages[::2], messages[1::2]), 1):
    assert sent["event"] == "request" and sent["q"] == q
    assert sent["op"] == ("AS1_W" if q == 1 else "AS1_HOLD")
    assert ack["event"] == "ack" and ack["q"] == q and ack["accepted"] is True
    assert 0 <= ack["ms"] - sent["ms"] < 150  # browser elapsed time, not UART arrival age

views = [e for e in events if e["event"] == "state"]
assert len(views) == 108
assert [v["phase"] for v in views] == ["LINK"]*103 + ["LINK_STOP"]*4 + ["LINK_OK"]
for v in views:
    assert v["boot"] == trial["boot"] and v["owner"] == v["session"] == trial["session"]
    assert v["kind"] == "pv_state" and v["target"] == 2 and v["sel"] == 1
    assert v["fresh"] and v["drive"] and v["reason"] == ""
    assert v["left"] == v["lc"] == 0 and v["rc"] >= 0
assert [v["right"] for v in views] == [0]*10 + [90]*83 + [0]*15
assert max(v["rc"] for v in views) == 500
assert (views[10]["ms"], views[92]["ms"]) == (632, 5551)
assert [(v["ms"], v["rc"]) for v in views[93:98]] == [
    (5611, 470), (5671, 470), (5731, 280), (5792, 280), (5851, 0)]
assert all(v["rc"] == 0 for v in views[97:])
assert all(a["echoes"] <= b["echoes"] for a, b in zip(views, views[1:]))
assert views[-1]["echoes"] == 53
proof = views[-1]["proof47"]
assert [v["proof47"]["stage"] for v in views[-5:]] == [1, 2, 2, 2, 3]
assert all((v["proof47"]["stm"], v["proof47"]["stop"]) == (proof["stm"], proof["stop"])
           for v in views[-5:])
assert proof["ack"] == 22555 and proof["first"] - proof["ack"] == 79
assert proof["second"] - proof["first"] == 100
print("R only, 83/108 views at 90 permille, 52 WS acknowledgments, 53 board echoes")
print("LINK_OK, stop ACK +79/+179 ms, first displayed zero PWM to zero speed:",
      views[97]["ms"] - views[93]["ms"], "ms (browser observation only)")

tail = [json.loads((here / "first_status.json").read_bytes())]
tail.extend(json.loads(row) for row in (here / "shutdown.jsonl").read_text().splitlines())
tail.extend(json.loads(path.read_bytes()) for path in sorted(here.glob("status_*.json")))
assert len(tail) == 44
assert all(datetime.fromisoformat(a["local_time"]) < datetime.fromisoformat(b["local_time"])
           for a, b in zip(tail[1:40], tail[2:41]))
assert all(a["stm_t_ms"] < b["stm_t_ms"] and a["uptime_ms"] < b["uptime_ms"]
           for a, b in zip(tail, tail[1:]))
for s in tail:
    assert s["source"] == "STM_UART" and s["stm_connected"] and not s["stm_stale"]
    assert s["boot_id"] == trial["boot"] and s["pair41"]["stm"] == proof["stm"]
    assert s["last_seq"] == proof["stop"] and s["stm_t_ms"] > proof["second"]
    assert s["pair41"]["mode"] == "AIR048" and s["pair41"]["state"] == "MATCH"
    assert s["reason"] == "ESTOP_ACTIVE" and s["encoder_valid"] and not s["encoder_arm_valid"]
    assert s["left_pwm"] == s["right_pwm"] == s["left_cps"] == s["right_cps"] == 0
    assert s["err"] == s["drop"] == 0
    assert (int(s["left_count"]), int(s["right_count"])) == (-1, 2165)
assert all(s["k1"]["valid"] and s["k1"]["state"] == "BOTH_LOW" for s in tail[-6:])
print("Post-run HTTP samples:", len(tail), "last J7/J8 in uV:",
      tail[-1]["k1"]["j7_uv"], tail[-1]["k1"]["j8_uv"])

# PC device presence was sampled separately from the network replies.
devices = (here / "usb_presence.tsv").read_text().splitlines()
assert devices[0].split() == ["pc_time", "ST_LINK", "ESP32"]
assert all(row.split()[1:] == ["1", "1"] for row in devices[1:-1])
assert devices[-1].split()[1:] == ["0", "0"]
print("Both USB devices absent at", devices[-1].split()[0])
