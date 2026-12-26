"""Replay saved browser events and post-run status. No device access."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

if not __debug__:
    sys.exit("Run without -O")
here = Path(__file__).resolve().parent
for directory in (here, here.parent / "air_right_c68"):
    digest, filename = (directory / "SHA256SUMS").read_text().splitlines()[0].split()
    assert sha256((directory / filename).read_bytes()).hexdigest() == digest
digest, name = (here / "SHA256SUMS").read_text().splitlines()[1].split()
assert sha256((here / name).read_bytes()).hexdigest() == digest

left = json.loads((here / "TMR_C48_1798307169192.json").read_bytes())
right = json.loads((here.parent / "air_right_c68/TMR_C48_1798306779452.json").read_bytes())
assert left["schema"] == 48 and left["side"] == "L" and right["side"] == "R"
events = left["events"]
assert all(a["ms"] <= b["ms"] for a, b in zip(events, events[1:]))
req, ack, states = ([e for e in events if e["event"] == t] for t in ("request", "ack", "state"))
assert len(events) == 212 and len(states) == 107
assert [e["op"] for e in req] == ["AS1_W"] + ["AS1_HOLD"] * 51
assert [e["q"] for e in req] == [e["q"] for e in ack] == list(range(1, 53))
assert all(a["accepted"] and 0 <= a["ms"] - q["ms"] < 150 for q, a in zip(req, ack))
assert all(v["boot"] == left["boot"] and v["owner"] == v["session"] == left["session"]
           and v["target"] == 1 and v["fresh"] and not v["reason"] for v in states)
assert [v["phase"] for v in states] == ["LINK"] * 103 + ["LINK_STOP"] * 3 + ["LINK_OK"]
assert all(s["right"] == s["rc"] == 0 and s["lc"] >= 0 for s in states)
start = next(i for i, v in enumerate(states) if v["left"])
assert [s["left"] for s in states] == [0]*start + [90]*84 + [0]*(107-start-84)
assert (states[start]["ms"], states[start+83]["ms"], states[start+84]["ms"]) == (599, 5579, 5639)
assert next(s["ms"] for s in states if s["lc"]) == 719
assert max(s["lc"] for s in states) == 570
assert next(s["ms"] for s in states[start+84:] if not s["lc"]) == 5940
assert all(s["left"] == s["lc"] == 0 for s in states if s["ms"] >= 5940)
last = states[-1]
d, proof = last["start67"], last["proof47"]
assert d == dict(base=3683611992, offer=104, admit=63, tx=82, sent=True, rx=-1,
                 check=107, why="accepted", next=0, pair="")
assert 0 <= d["admit"] <= d["tx"] < 110 and d["check"] < 150
assert proof == dict(stage=3, stm=1221102576, stop=d["base"]+4095, ack=30485, first=30542, second=30642)
assert proof["first"]-proof["ack"] < 400 and proof["second"]-proof["first"] == 100
assert last["echoes"] == 53 and last["ms"] == 6419 and events[-1]["ms"] == 6420
assert left["result"] == events[-1]["text"] == "완료 · 정지 확인"
after = [json.loads(line) for line in (here / "after.jsonl").read_text().splitlines()]
assert len(after) == 4
for v in after:
    assert v["boot_id"] == left["boot"] and v["pair41"]["stm"] == proof["stm"]
    assert v["last_seq"] == proof["stop"] and v["reason"] == "ESTOP_ACTIVE" and not v["stm_stale"]
    assert all(v[k] == 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps", "err", "drop"))
    assert (int(v["left_count"]), int(v["right_count"])) == (2491, -1)
assert after[-1]["k1"]["state"] == "BOTH_LOW"

# Browser sample medians only. No common clock or wheel speed calibration is assumed.
for t, key, target, mid in ((left, "lc", "left", 500), (right, "rc", "right", 450)):
    series = [e for e in t["events"] if e["event"] == "state" and 1000 <= e["ms"] < 5000]
    assert len(series) == 67 and all(s[target] == 90 for s in series)
    assert median(s[key] for s in series) == mid
print("C-69 PASS: left only, 84 PWM samples, first selection at 107 ms, stop proof +57/+157 ms")
