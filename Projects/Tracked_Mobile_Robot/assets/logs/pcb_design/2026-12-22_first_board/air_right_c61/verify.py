"""C-61 offline evidence. Keep encoder, PWM and ADC timestamps separate."""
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
from export_current_adc import read_current
from monitor_c46 import replay

if not __debug__:
    sys.exit("Use Python without -O")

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

assert raw.count(b"ENC_SELF_TEST") == 2 and raw.count(b"AIR48,") == 1
boot = raw.rsplit(b"ENC_SELF_TEST", 1)[1]
event = next(line.decode() for line in boot.splitlines() if line.startswith(b"AIR48,"))
log = dict(item.split("=") for item in event.split(",")[1:])
assert log["tag"] == "MXURF090050167" and log["phase"] == "6" and log["reason"] == "reverse"
on, off, end = (int(log[k]) for k in ("on", "off", "end"))
assert (on, off, end) == (47729, 52729, 52782)

# Measure the mean over full ADC blocks. Do not interpolate across the PWM edges.
adc = read_current(boot[:boot.rindex(b"\n")+1].splitlines(keepends=True))
zero = [r for r in adc if on - 2200 < r["board_ms"] <= on - 200]
run = [r for r in adc if on + 100 <= r["board_ms"] <= off]
assert (len(zero), len(run)) == (20, 49)
pins = ("pc0_pin_v", "pc1_pin_v")
baseline = [mean(float(r[k]) for r in zero) for k in pins]


def amps(row):
    return [(float(row[k]) - base) / .044 for k, base in zip(pins, baseline)]


currents = [round(mean(series), 3) for series in zip(*(amps(r) for r in run))]
assert currents == [-.003, .235]
enc = [tuple(map(int, m)) for m in re.findall(
    rb"(?m)^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", boot)]
assert all(a[0]+1 == b[0] for a, b in zip(enc, enc[1:]))
counts = {ms: (32768-l, r-2147483648) for _, ms, l, r in enc}
assert next((ms, pair) for ms, pair in counts.items() if pair[1]) == (on+50, (0, 9))
assert all(l == 0 for ms, (l, r) in counts.items() if ms < 68003)
assert [counts[off+t] for t in (-45, 66, 166)] == [(0, 2190), (0, 2219), (0, 2218)]
assert all(pair == (0, 2218) for ms, pair in counts.items() if off+166 <= ms < 68003)
assert counts[68003] == (-1, 2219)  # Later supply decay, outside the run.
assert Counter((r["left_pwm"], r["right_pwm"]) for r in status
               if r["left_pwm"] or r["right_pwm"]) == {(0, 90): 34}
web = json.loads((HERE / "TMR_C48_1798291732882.json").read_text())
assert web["schema"] == 48 and web["side"] == "R"
assert web["events"][0]["op"] == "AS1_W" and web["events"][1]["accepted"]
stop = web["events"][-2]
assert (stop["phase"], stop["reason"], stop["echoes"]) == ("LINK_ABORTED", "new_offer", 47)
proof = stop["proof47"]
assert proof["stage"] == 3 and proof["stm"] == 2887838398
assert proof["stop"] == int(log["base"]) + 4095
assert (proof["ack"], proof["first"], proof["second"]) == (52810, 53034, 53134)
reports = [s for s in status if s["boot_id"] == web["boot"]]
assert any(s["pair41"]["state"] == "MATCH" and s["state"] == "DISARMED"
           and s["k1"] and s["k1"]["state"] == "J7_ONLY" for s in reports)
assert all(s["encoder_valid"] and s["left_cps"] == 0 and int(s["left_count"]) == 0
           and s["right_cps"] >= 0 for s in reports if s["right_pwm"])
assert any(s["last_seq"] == proof["stop"] and s["stm_t_ms"] == proof["second"]
           and s["state"] == "DISARMED" and int(s["right_count"]) == 2218
           and s["left_pwm"] == s["right_pwm"] == s["left_cps"] == s["right_cps"] == 0
           for s in reports)
assert rows[-1]["k1"] == "BOTH_LOW" and status[-1]["reason"] == "ESTOP_ACTIVE"
assert len(rows) == 2935 and len(status) == 1876
assert not any(r["issues"] for r in rows)
assert audit.issues == 1 and audit.problem == "trailing partial USB record"
assert raw.rsplit(b"\n", 1)[-1].startswith(b"ENC,seq=2232,")
assert web["events"][-1]["text"] == "중단 · 정지 확인 · new_offer"
assert any(s["encoder_t_ms"] == off + 103 and int(s["right_count"]) == 2218
           and s["right_cps"] == 480 and s["right_pwm"] == 0 for s in reports)
active = [s for s in reports if s["right_pwm"]]
assert len(active) == 34 and max(s["right_cps"] for s in active) == 510
assert all(s["right_pwm"] == 90 and on <= s["stm_t_ms"] < off for s in active)
assert all(r["k1"] == "BOTH_HIGH" for r in rows
           if r["boot"] == 2 and on <= r["ms"] <= proof["second"])
assert all(status[-1][k] == 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
assert counts[on-50] == (0, 0)
assert [counts[on+t][1] for t in range(50, 500, 100)] == [9, 44, 79, 111, 146]

# Keep each series on its own STM clock field. No forward fill, in particular
# no observed counter value at the fault timestamp itself.
events = [(on, "AIR48.on"), (off, "AIR48.off"), (end, "AIR48.reverse")]
events.extend((proof[k], "proof47." + k) for k in ("ack", "first", "second"))
events.extend((t, "USB.ENC", *pair) for t, pair in counts.items()
              if on-100 <= t <= off+500)
events.extend((s["encoder_t_ms"], "HTTP.encoder", s["left_count"], s["right_count"])
              for s in reports if s["encoder_valid"] and on-100 <= s["encoder_t_ms"] <= off+500)
events.extend((s["stm_t_ms"], "HTTP.telemetry", "", "", s["left_pwm"], s["right_pwm"],
               s["left_cps"], s["right_cps"]) for s in reports
              if on-100 <= s["stm_t_ms"] <= off+500)
events.extend((r["board_ms"], "USB.CURRENT_ADC", "", "", "", "", "", "",
               *(f"{a:.4f}" for a in amps(r))) for r in run)
table = io.StringIO()
writer = csv.writer(table, lineterminator="\n")
fields = ("stm_ms", "from_on_ms", "from_off_ms", "source", "left_count", "right_count",
          "left_permille", "right_permille", "left_cps", "right_cps", "j3_est_A", "j4_est_A")
writer.writerow(fields)
for ms, *data in sorted(events, key=lambda e: e[0]):
    values = [ms, ms-on, ms-off, *data]
    writer.writerow(values + [""] * (len(fields) - len(values)))
path = HERE / "timeline.csv"
if sys.argv[1:] == ["--write"]:
    path.write_bytes(table.getvalue().encode())
assert path.read_bytes() == table.getvalue().encode()
print("C-61", off-on, "ms, reverse at off +", end-off, "ms, J3/J4 A", currents,
      "stop stage", proof["stage"], "timeline", len(events), "verified")
