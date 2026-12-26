"""Reconcile two C-48 exports with C-60 STM32 and ESP32 evidence offline."""
from collections import Counter
from pathlib import Path
from statistics import mean
import gzip
import hashlib
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_current_adc import read_current
from monitor_c46 import replay

if not __debug__:
    sys.exit("Run without -O")

usb = HERE / "usb"
for line in (HERE / "SHA256SUMS").read_text().splitlines():
    digest, path = line.split()
    assert hashlib.sha256((HERE / path).read_bytes()).hexdigest() == digest
raw = (usb / "raw.bin").read_bytes()
with gzip.open(usb / "reads.time.gz", "rt") as reads:
    assert sum(int(line.split()[1]) for line in reads) == len(raw)
rows, audit = replay(usb)
status = [json.loads(line) for line in (usb / "status.jsonl").read_text().splitlines()]
print("Replay", len(rows), audit.issues, audit.problem, "HTTP", len(status))
assert raw.count(b"ENC_SELF_TEST") == raw.count(b"AIR48,") == 1
boot = raw.split(b"ENC_SELF_TEST")[1]
assert (b"AIR48,base=497667604,tag=MXULF090050143,phase=7,on=43885,off=48885,"
        b"end=49576,reason=done," in boot)
adc = read_current(boot[:boot.rindex(b"\n") + 1].splitlines(keepends=True))
assert adc[0]["seq"] == 1
on, off = 43885, 48885
zero = [r for r in adc if on - 2200 < r["board_ms"] <= on - 200]
run = [r for r in adc if on + 100 <= r["board_ms"] <= off]
assert (len(zero), len(run)) == (20, 49)
for pin, amps in (("pc0_pin_v", .210), ("pc1_pin_v", -.002)):
    current = (mean(float(r[pin]) for r in run) - mean(float(r[pin]) for r in zero)) / .044
    assert round(current, 3) == amps
    print(pin, round(current, 5), "A")

# Compare raw timer snapshots with the firmware convention (left = -TIM3).
enc = [tuple(map(int, m)) for m in re.findall(
    rb"(?m)^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", boot)]
assert all(a[0]+1 == b[0] for a, b in zip(enc, enc[1:]))
points = [(ms-on, 32768-l, r-2147483648) for _, ms, l, r in enc]
assert next(pt for pt in points if pt[1]) == (77, 24, 0)
assert all(r == 0 for t, l, r in points if t <= 6000)
assert all((l, r) == (2600, 0) for t, l, r in points if 5100 <= t <= 74000)
assert next(pt for pt in points if pt[2]) == (131376-on, 2599, -1)
assert Counter((s["left_pwm"], s["right_pwm"]) for s in status if
               s["left_pwm"] or s["right_pwm"]) == {(90, 0): 33}
assert all(s["right_cps"] == 0 and s["encoder_valid"] for s in status if s["left_pwm"])
left, right = [json.loads(p.read_text()) for p in sorted(HERE.glob("TMR_C48_*.json"))]
assert left["boot"] != right["boot"]
for doc, side, phase, reason, echoes in [
        (left, "L", "LINK_OK", "", 53), (right, "R", "LINK_ABORTED", "link_not_ready", 0)]:
    assert doc["schema"] == 48 and doc["side"] == side
    assert doc["events"][0]["op"] == "AS1_W" and doc["events"][1]["accepted"]
    event = doc["events"][-2]
    assert (event["phase"], event["reason"], event["echoes"]) == (phase, reason, echoes)
    proof = event["proof47"]
    assert proof["stage"] == 3 and proof["stm"] == 2693840144
    assert proof["first"] > proof["ack"] and proof["second"] == proof["first"] + 100
    reports = [s for s in status if s["boot_id"] == doc["boot"]]
    assert any(s["last_seq"] == proof["stop"] and s["state"] == "DISARMED"
               and s["left_pwm"] == s["right_pwm"] == s["left_cps"] == s["right_cps"] == 0
               for s in reports)
    print(side, doc["result"], proof["stm"])

# The partial last IMU message and the combined TEMP/K1 line are outside the drive.
assert len(rows) == 3000 and len(status) == 1860 and audit.issues == 3
assert audit.problem == "trailing partial USB record" and raw.endswith(b"IMU")
second = [r for r in rows if r["boot"] == 2]
assert [r["seq"] for r in second] == [i for i in range(1, 2873) if i != 890]
assert all(r["k1"] == "BOTH_HIGH" for r in second if 8134 <= r["ms"] < 127834)
assert rows[-1]["k1"] == "BOTH_LOW" and status[-1]["reason"] == "ESTOP_ACTIVE"
assert all(status[-1][k] == 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
assert list(dict.fromkeys(r["boot_id"] for r in status)) == [
    862149918, left["boot"], 935819075, right["boot"]]
print("C-60 OK")
