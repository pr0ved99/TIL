"""Extract the two tables for GND180 trial 2615336552. No hardware access."""
import csv
import json
from pathlib import Path
from statistics import mean
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import Monitor

trial = json.loads((HERE / "TMR_G180_1798449589736.json").read_bytes())
last = [e for e in trial["events"] if e["event"] == "state"][-1]
with ZipFile(HERE / "capture.zip") as z:
    raw = z.read("raw.bin").splitlines(keepends=True)
    timing = z.read("rx.time").decode().splitlines()[1:-1]
    wifi = list(map(json.loads, z.read("status.jsonl").splitlines()))

monitor = Monitor()
adc, enc = {}, {}
for line, stamp in zip(raw, timing, strict=True):
    row = monitor.usb(stamp.split()[0], line)
    if monitor.boot != 2:
        continue
    if row:
        adc[row["ms"]] = row
    if line.startswith(b"ENC,"):
        _, ms, l, r = [int(part.split(b"=")[1]) for part in line.split(b",")[1:]]
        enc[ms] = l, r

g = monitor.ground_end
on, off = g["gd_on"], g["gd_off"]
proof = last["proof47"]
assert g["gd_base"] == last["start67"]["base"] == proof["stop"] - 4095
assert g["gd_reason"] == "skew" and not monitor.issues
peer = [w for w in wifi if w["boot_id"] == trial["boot"] and
        w["pair41"]["stm"] == proof["stm"]]
start = next(w for w in peer if w["last_seq"] == g["gd_base"] + 3)
print("START, on, off (STM ms)", start["stm_t_ms"] - start["command_age_ms"], on, off)
print("ADC end", adc[max(adc)]["k1"], "Wi-Fi end", peer[-1]["reason"])
print("Progress at cut", g["gd_last_l_count"], g["gd_last_r_count"])

# Reconstruct duty from applied level count and first confirmed level.
# A partial level has no second reading. Do not pad it with zeroes.
windows = [tuple(map(int, t.split(":"))) for t in g["gd_windows"].split("/")]
levels = trial["levelsPm"]
with (HERE / "steps.csv").open("w", newline="") as output:
    out = csv.writer(output, lineterminator="\n")
    out.writerow(["step", "L_pm", "R_pm", "dt1_ms", "L1", "R1", "dt2_ms", "L2", "R2"])
    for n in range(g["gd_steps"]):
        l, r = (min(levels[n], g[key] or levels[n]) for key in ("gd_hit_l_pm", "gd_hit_r_pm"))
        pair = windows[2*n:2*n+2]
        out.writerow([n+1, l, -r, *pair[0], *(pair[1] if len(pair) == 2 else ("", "", ""))])

# 100 ADC blocks preceding on. ENC and ADC have different clocks in this trace.
base = sorted(t for t in adc if t < on)[-100:]
origin = enc[base[-1] + 1]
assert all(adc[t]["k1"] == "BOTH_HIGH" and enc[t + 1] == origin for t in base)
zero = [mean(adc[t][key] for t in base) for key in ("j3_v", "j4_v")]
print("Zero references V", *zero)
with (HERE / "timeline.csv").open("w", newline="") as output:
    out = csv.writer(output, lineterminator="\n")
    out.writerow(["source", "stm_ms", "from_on_ms", "L_fwd", "R_rev", "gap", "J3_delta_mV",
                  "J4_delta_mV", "J7_V", "J8_V"])
    times = sorted(t for t in (set(adc) | set(enc) | {off}) if on - 155 <= t <= on + 660)
    for t in times:
        if t in adc:
            a = adc[t]
            delta = [round((a[k] - v)*1000, 3) for v, k in zip(zero, ("j3_v", "j4_v"))]
            out.writerow(["ADC", t, t-on, "", "", "", *delta, a["j7_v"], a["j8_v"]])
        if t == off or t in enc:
            if t == off:
                l, r = g["gd_last_l_count"], g["gd_last_r_count"]
            else:
                l, r = (a-b for a, b in zip(origin, enc[t]))
            out.writerow(["skew" if t == off else "ENC", t, t-on, l, r, abs(l-r), "", "", "", ""])
