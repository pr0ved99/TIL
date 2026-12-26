"""Reproduce the C-68 right trial from the three captures without board access."""
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import diagnostics, replay
from export_adc_blocks import CURRENT_SENSITIVITY_V_PER_A

if not __debug__:
    sys.exit("Run without -O")
for item in (HERE / "SHA256SUMS").read_text().splitlines():
    digest, name = item.split()
    assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, name

usb = HERE / "usb"
raw = (usb / "raw.bin").read_bytes()
with gzip.open(usb / "reads.time.gz", "rt") as f:
    assert sum(int(line.split()[1]) for line in f) == len(raw)
rows, audit = replay(usb)
assert len(rows) == 2481 and audit.issues == 2 and audit.problem == "trailing partial USB record"
lines = raw.split(b"\n")
assert lines[4988].startswith(b"SENSOR_LINK,") and b"IMU_PKT," in lines[4988]
assert len(lines) == 12904 and lines[-1].endswith(b",gyro")
_, previous, run = raw.split(b"ENC_SELF_TEST")
for section, n, errors in ((previous, 96, 1), (run, 152, 0)):
    ds = diagnostics(section.splitlines(keepends=True))
    assert len(ds) == n and all(d["lost"] == 0 and d["err"] == d["irq"] == d["ore"] == errors for d in ds)
assert raw.count(b"AIR48,") == 1
line = next(l for l in run.splitlines() if l.startswith(b"AIR48,"))
log = dict(p.split("=") for p in line.decode().split(",")[1:])
assert (log["tag"], log["phase"], log["reason"]) == ("MXURF090050167", "7", "done")
on, off, end = (int(log[k]) for k in ("on", "off", "end"))
assert (on, off, end) == (41218, 46218, 46977)
assert [int(log[k]) for k in ("valid", "sample", "prev", "count", "cps", "back")] == [1, 46974, 2220, 2220, 0, 0]

web = json.loads((HERE / "TMR_C48_1798306779452.json").read_bytes())
assert web["side"] == "R" and web["boot"] == 3439039846 and web["schema"] == 48
ev = web["events"]
req, acks, states = ([e for e in ev if e["event"] == k] for k in ("request", "ack", "state"))
assert [e["op"] for e in req] == ["AS1_W"] + ["AS1_HOLD"] * 53
assert [e["q"] for e in req] == [e["q"] for e in acks] == list(range(1, 55))
assert all(e["accepted"] for e in acks)
assert len(states) == 109 and all(s["boot"] == web["boot"] and s["target"] == 2 for s in states)
assert Counter((s["left"], s["right"]) for s in states) == {(0, 0): 25, (0, 90): 84}
assert all(s["lc"] == 0 for s in states)
last = states[-1]
assert last["phase"] == "LINK_OK" and last["echoes"] == 54
assert ev[-1]["text"] == web["result"] == "완료 · 정지 확인"
assert last["ms"] == 6490 and (last["right"], last["rc"]) == (0, 0)
d = last["start67"]
assert d == dict(admit=62, tx=73, sent=True, check=96, why="accepted", rx=-1,
                 offer=179, base=int(log["base"]), next=0, pair="")
assert 0 <= d["admit"] <= d["tx"] < 110 and d["check"] < 150
proof = last["proof47"]
assert proof == dict(stage=3, stm=2167696903, stop=d["base"]+4095,
                     ack=46979, first=47034, second=47134)
assert proof["first"] - proof["ack"] < 400 and proof["second"] - proof["first"] == 100

status = [json.loads(s) for s in (usb / "status.jsonl").read_text().splitlines()]
reports = [s for s in status if s["boot_id"] == web["boot"]]
assert len(status) == 1592 and len(reports) == 949
assert all(s["stm_connected"] and not s["stm_stale"] and s["pair41"]["stm"] == proof["stm"]
           and s["err"] == s["drop"] == s["left_pwm"] == s["left_cps"] == 0 for s in reports)
assert any(s["pair41"]["state"] == "MATCH" and s["state"] == "DISARMED"
           and s["k1"]["state"] == "J7_ONLY" for s in reports)
assert any(s["last_seq"] == d["base"] and s["stm_t_ms"] == 40734
           and s["pair41"]["ms"] + d["check"] == 40720 for s in reports)
active = [s for s in reports if s["right_pwm"]]
assert len(active) == 33 and max(s["right_cps"] for s in active) == 520
assert all(s["right_pwm"] == 90 and s["state"] == "ARMED" and s["encoder_arm_seq"] == d["base"]+1
           and s["pair41"]["state"] == "STALE" and s["pair41"]["age_ms"] >= 300
           and s["encoder_valid"] and s["right_cps"] > 0 and on <= s["stm_t_ms"] < off for s in active)
assert [(s["encoder_t_ms"]-off, int(s["right_count"]), s["right_cps"])
        for s in reports if off < s["encoder_t_ms"] <= off+316] == [(11, 2215, 430), (116, 2220, 30), (316, 2220, 0)]
assert any(s["stm_t_ms"] == proof["second"] and s["last_seq"] == proof["stop"] and
           s["state"] == "DISARMED" and s["right_pwm"] == s["right_cps"] == 0 for s in reports)
assert next(s["stm_t_ms"] for s in reports if s["reason"] == "ESTOP_ACTIVE") == 58034
assert reports[-1]["reason"] == "ESTOP_ACTIVE" and reports[-1]["k1"]["state"] == "BOTH_LOW"
assert reports[-1]["right_pwm"] == reports[-1]["right_cps"] == 0

enc = []
for line in run.splitlines():
    if line.startswith(b"ENC,"):
        n, ms, t3, t5 = map(int, re.fullmatch(rb"ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)", line).groups())
        assert n == len(enc)+1
        enc.append((ms, 32768-t3, t5-2147483648))
assert len(enc) == 1522 and (41163, 0, 0) in enc and (41263, 0, 9) in enc
assert (46166, 0, 2188) in enc and (46266, 0, 2220) in enc
assert all(left == 0 for ms, left, right in enc if ms < 62574)
assert all(right == 2220 for ms, left, right in enc if off < ms < 62574)
assert all((left, right) == (-1, 2221) for ms, left, right in enc if ms >= 62574)
assert (62574, -1, 2221) in enc
adc = [v for v in rows if v["boot"] == 2]
assert len(adc) == 1522 and all(v["issues"] == 1 for v in adc)
baseline = [v for v in adc if on-2100 <= v["ms"] < on-100]
full = [v for v in adc if on+100 <= v["ms"] <= off]
assert len(baseline) == 20 and len(full) == 49
assert all(v["k1"] == "BOTH_HIGH" for v in adc if on-2100 <= v["ms"] <= end)
assert [v["j7_v"] for v in adc if 62434 <= v["ms"] <= 62634] == [12.617615, 10.690892, 2.809675]
zero = [mean(v[k] for v in baseline) for k in ("j3_v", "j4_v")]
def amps(v):
    return [(v[k] - z) / CURRENT_SENSITIVITY_V_PER_A for k, z in zip(("j3_v", "j4_v"), zero)]

# Separate sample clocks on the STM32. No inferred or interpolated times.
events = [(on, "AIR48.on"), (off, "AIR48.off"), (end, "AIR48.done")]
events.extend((proof[k], "proof47."+k) for k in ("ack", "first", "second"))
events.extend((ms, "USB.ENC", left, right) for ms, left, right in enc)
events.extend((s["encoder_t_ms"], "HTTP.encoder", s["left_count"], s["right_count"]) for s in reports if s["encoder_valid"])
events.extend((s["stm_t_ms"], "HTTP.telemetry", "", "", s["left_pwm"], s["right_pwm"], s["left_cps"], s["right_cps"]) for s in reports)
events.extend((v["ms"], "USB.ADC", "", "", "", "", "", "", v["j7_v"], v["j8_v"],
               *(round(x, 4) for x in amps(v))) for v in adc)
out = io.StringIO()
writer = csv.writer(out, lineterminator="\n")
columns = "stm_ms from_on_ms from_off_ms source left_count right_count left_permille right_permille left_cps right_cps j7_v j8_v j3_est_A j4_est_A".split()
writer.writerow(columns)
for ms, *row in sorted(events, key=lambda event: event[0]):
    if on-2100 <= ms <= off+1200 or 57700 <= ms <= 58400 or 62100 <= ms <= 63000:
        values = [ms, ms-on, ms-off, *row]
        writer.writerow(values + [""]*(len(columns)-len(values)))
path = HERE / "timeline.csv"
if sys.argv[1:] == ["--write"]:
    with path.open("xb") as f:
        f.write(out.getvalue().encode())
assert path.read_bytes() == out.getvalue().encode()
print("C-68 PASS. STM check", d["check"], "ms, PWM", off-on, "ms, done after", end-off, "ms.")
print("J3/J4 delta (A)", [round(mean(amps(v)[i] for v in full), 4) for i in range(2)])
