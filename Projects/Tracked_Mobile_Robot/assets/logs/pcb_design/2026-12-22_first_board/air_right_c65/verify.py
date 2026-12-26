"""Read-only C-65 capture audit. Keep the two recorder intervals separate."""
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from statistics import mean
import gzip
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import diagnostics, replay

if not __debug__:
    sys.exit("Run without -O")
for line in (HERE / "SHA256SUMS").read_text().splitlines():
    digest, name = line.split()
    assert sha256((HERE / name).read_bytes()).hexdigest() == digest, name


def read(folder, blocks, count):
    path = HERE / folder
    raw = (path / "raw.bin").read_bytes()
    with gzip.open(path / "reads.time.gz", "rt") as reads:
        assert sum(int(r.split()[1]) for r in reads) == len(raw)
    rows, audit = replay(path)
    assert len(rows) == blocks and audit.issues == 1
    assert audit.problem == "trailing partial USB record"
    assert b"AIR48," not in raw
    status = [json.loads(line) for line in (path / "status.jsonl").read_text().splitlines()]
    assert len(status) == count
    assert all(s["left_pwm"] == s["right_pwm"] == 0 for s in status)
    print(folder, len(rows), "ADC pairs,", len(status), "status rows, PWM zero")
    return raw, rows, status


first, pre, start = read("usb", 2999, 1947)
raw, adc, web = read("usb2", 2562, 1705)
assert b"\xf7IMU_PKT" in first and first.endswith(b"ENC,seq=343,t_ms=")
assert first.count(b"ENC_SELF_TEST") == 2 and b"ENC_SELF_TEST" not in raw
assert pre[-1]["seq"] == 342 and adc[0]["seq"] == 346
assert all(r["k1"] == "J7_ONLY" for r in (pre[-1], adc[0]))
assert start[-1]["boot_id"] == web[0]["boot_id"] == 784588544
assert [(r["seq"], r["ms"]) for r in adc] == [(346+i, 34834+100*i) for i in range(2562)]
assert all(r["usb_err"] == 0 for r in adc)
for data, count in [(first.rsplit(b"ENC_SELF_TEST", 1)[1], 34), (raw, 256)]:
    counters = diagnostics(data.splitlines(keepends=True))
    assert len(counters) == count
    assert all(d["err"] == d["irq"] == d["ore"] == d["lost"] == 0 for d in counters)

enc = [tuple(map(int, m)) for m in re.findall(
    rb"(?m)^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", raw)]
assert [seq for seq, *_ in enc] == list(range(346, 2906))
assert [(ms, a, b) for _, ms, a, b in enc if ms == 176764] == [(176764, 32769, 2147483649)]
for _, ms, a, b in enc:
    edge = int(ms >= 176764)
    assert (32768-a, b-2147483648) == (-edge, edge)

assert all(s["boot_id"] == 784588544 and s["pair41"]["stm"] == 1762567775
           and s["err"] == s["drop"] == 0 and not s["stm_stale"] for s in web)
both = [s for s in web if s["k1"]["state"] == "BOTH_HIGH"]
assert len(both) == 768
assert all(s["state"] == "DISARMED" and s["encoder_valid"] and not s["encoder_arm_valid"]
           and s["left_cps"] == s["right_cps"] == int(s["left_count"]) == int(s["right_count"]) == 0
           for s in both)
assert [s["last_seq"] for s in both] == [2717834283]*61 + [2717838379]*707
assert [(k, len(list(g))) for k, g in groupby(both, key=lambda s:s["pair41"]["state"])] == [
    ("MATCH", 60), ("CANCEL", 3), ("CHECK", 1), ("MATCH", 704)]
assert [s["pair41"]["ms"] for s in both[59:65]] == [66121, 66321, 66321, 66521, 66722, 66922]
for s in both[59:65]:
    print(s["local_time"], s["pair41"]["ms"], s["pair41"]["state"], s["last_seq"])
high = [r for r in adc if r["k1"] == "BOTH_HIGH"]
assert (len(high), high[0]["ms"], high[-1]["ms"]) == (1155, 57234, 172634)
volts = {(r["seq"], r["ms"], round(1e6*r["j7_v"]), round(1e6*r["j8_v"])) for r in high}
assert all(tuple(s["k1"][k] for k in ("seq", "ms", "j7_uv", "j8_uv")) in volts for s in both)
base = [r for r in high if 64000 < r["ms"] <= 66000]
near = [r for r in high if 66000 < r["ms"] <= 67000]
assert (len(base), len(near)) == (20, 10)
for pin in ("j3_v", "j4_v"):
    offset = mean(r[pin] for r in base)
    delta = [(r[pin] - offset)/0.044 for r in near]
    assert max(map(abs, delta)) < .007
    print(pin, "estimated difference mA", round(1000*mean(delta), 3),
          "largest absolute block mA", round(1000*max(map(abs, delta)), 3))
assert all(12.47 < r[k] < 12.48 for r in near for k in ("j7_v", "j8_v"))
last = web[-1]
assert last["reason"] == "ESTOP_ACTIVE" and last["k1"]["state"] == "BOTH_LOW"
assert (last["k1"]["j7_uv"], last["k1"]["j8_uv"]) == (29242, 16357)
assert last["left_cps"] == last["right_cps"] == 0
print("C-65: no motion seen. Post-motion stop check not exercised.")
