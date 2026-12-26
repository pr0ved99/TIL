"""C-58. Recheck the C-56 left start on the MCU clock, without connecting to hardware."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[4]
SOURCE = HERE.parent / "air_left_c56"
USB = SOURCE / "usb"
sys.path.insert(0, str(PROJECT / "04_PC_Serial_Control/tools"))
sys.path.insert(0, str(PROJECT / "05_ROS2_Integration/bench/nav2_first_goal"))
from export_adc_blocks import CURRENT_SENSITIVITY_V_PER_A as SENS
from monitor_c46 import replay
from motor_bench import FIELDS, recover

if not __debug__:
    sys.exit("Do not disable the checks with -O")

# Verify the archived inputs, then split both channels by boot before comparing ticks.
for entry in (SOURCE / "SHA256SUMS").read_text().splitlines():
    digest, name = entry.split()
    if name.startswith("usb/"):
        assert sha256((SOURCE / name).read_bytes()).hexdigest() == digest, name
rows, audit = replay(USB)
assert len(rows) == 3811 and not audit.issues
event = next(r for r in rows if "air_end" in r)
on, off = event["air_on"], event["air_off"]
assert (event["boot"], on, off, event["air_phase"], event["air_reason"]) == (
    2, 58695, 58730, 5, "idle_moved")
assert (event["air_tag"], event["air_pub"], event["air_dma"], event["air_ndtr"]) == (
    "MXULF090050143", 584, 584, 1470)
assert SENS == 0.044
raw = (USB / "raw.bin").read_bytes()
assert raw.count(b"AIR48,") == 1
pairs = [tuple(map(int, x)) for x in re.findall(
    rb"(?m)^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", raw)]
counters = pairs[max(i for i, p in enumerate(pairs) if p[0] == 1):]
assert counters[0][1:] == (234, 32768, 2147483648)
tel = [s for line in (USB / "status.jsonl").read_text().splitlines()
       if (s := json.loads(line))["boot_id"] == 260571867]
assert not any(on <= s["stm_t_ms"] < off for s in tel)
assert max(s["stm_t_ms"] for s in tel if s["stm_t_ms"] < on) == on - 161
assert all(s["left_pwm"] == s["right_pwm"] == 0 for s in tel)
adc = [r for r in rows if r["boot"] == 2]
high = [r for r in adc if r["k1"] == "BOTH_HIGH"]
assert [r["ms"] for r in high] == list(range(36134, 109135, 100))
reference = [r for r in high if 56000 <= r["ms"] < 58000]  # same 20 blocks as C-56
other = [r for r in high if r["seq"] != event["seq"]]
assert len(reference) == 20 and len(other) == 730
assert event["ms"] == on + 39 and event["seq"] == 585
assert all((r["ms"] - 234) == 100 * r["seq"] for r in high)


def delta(r, k, ref=reference):
    return round((r[k] - mean(p[k] for p in ref)) * 1000, 5)  # mV


# Cross-check the event in raw ADC counts, independent of the VREFINT conversion.
counts = [tuple(map(int, x)) for x in re.findall(
    rb"(?m)^CURRENT_ADC,seq=(\d+),ms=(\d+),pc0_x100=(\d+),pc1_x100=(\d+),", raw)]
counts = counts[max(i for i, p in enumerate(counts) if p[0] == 1):]
assert [(i,t) for i,t,_,_ in counts] == [(r["seq"], r["ms"]) for r in adc]
assert counts[584][2:] == (204912, 204624)
rest = [counts[r["seq"] - 1] for r in other]
assert max(p[2] for p in rest) == 204759
assert min(p[3] for p in rest) <= 204624 <= max(p[3] for p in rest)
for k in ("j3_v", "j4_v", "j7_v", "j8_v"):
    values = [delta(r,k) for r in other]
    d = delta(event,k)
    print(k, "mV: event", d, "other range", min(values), max(values))
    assert (d > max(values)) == (k == "j3_v") and d >= min(values)
assert delta(event, "j3_v") == 1.6238 and delta(event, "j4_v") == 0.29735
# Shift the baseline to the last 2s and the first full 2s afterwards.
for ref in (adc[564:584], adc[585:605]):
    print("alternate baseline", ref[0]["ms"], [delta(event,k,ref) for k in ("j3_v","j4_v")])
    assert delta(event,"j3_v",ref) > 1.5 and abs(delta(event,"j4_v",ref)) < 0.4

# Each row is a real observation or an explicitly labelled command. No forward filling.
log = []
windows = []
for r in high:
    end = r["ms"] - on
    if not -61 <= end <= 539:
        continue
    start = end - 100
    overlap = max(0, min(end, off-on) - max(start, 0))
    mv = [delta(r,k) for k in ("j3_v", "j4_v")]
    ma = [round(v/SENS, 3) for v in mv]
    log.append(dict(t_ms=end, source="ADC", seq=r["seq"], start_ms=start,
                    overlap_ms=overlap, j3_delta_mv=mv[0], j4_delta_mv=mv[1],
                    j3_delta_ma=ma[0], j4_delta_ma=ma[1], j7_v=r["j7_v"], j8_v=r["j8_v"]))
    windows.append([start, end, *ma, r["j7_v"], r["j8_v"]])
assert [e["overlap_ms"] for e in log] == [0, 35, 0, 0, 0, 0, 0]
assert windows[1][:4] == [-61, 39, 36.905, 6.758]
assert windows[2][:4] == [39, 139, 1.791, 6.576]
assert max(delta(r, "j3_v") for r in other) == 0.5418
assert [r["seq"] for r in adc[585:590]] == [586, 587, 588, 589, 590]
assert all(min(p[k] for p in other) <= r[k] <= max(p[k] for p in other)
           for r in adc[585:590] for k in ("j3_v","j4_v"))

log += [dict(t_ms=0, source="AIR48_on", left_permille=90, right_permille=0),
        dict(t_ms=off-on, source="AIR48_idle_moved", left_permille=0, right_permille=0)]
enc = []
for seq, t, l, r in counters:
    if -61 <= t-on <= 539:
        enc.append([t-on, 32768-l, r-2147483648])
        log.append(dict(t_ms=t-on, source="USB_ENC", seq=seq, left_count=32768-l,
                        right_count=r-2147483648, tim3=l, tim5=r))
assert enc == [[-30,0,0]] + [[t,0,-1] for t in (70,170,270,370,470)]
reports = []
for s in tel:
    t = s["encoder_t_ms"] - on
    if not -61 <= t <= 539:
        continue
    assert s["encoder_valid"] and s["state"] == "DISARMED"
    assert s["stm_t_ms"] == s["encoder_t_ms"] + 4
    assert s["left_pwm"] == s["right_pwm"] == 0
    sample = [t, int(s["left_count"]), int(s["right_count"]), s["left_cps"], s["right_cps"]]
    reports.append(sample)
    log.append(dict(t_ms=t, source="TEL_encoder", left_count=sample[1], right_count=sample[2],
                    left_cps=sample[3], right_cps=sample[4]))
    log.append(dict(t_ms=s["stm_t_ms"]-on, source="TEL_PWM", left_permille=s["left_pwm"],
                    right_permille=s["right_pwm"]))
assert reports == [[35,0,-1,0,0],[135,0,-1,0,-10],[335,0,-1,0,0],[435,0,-1,0,0]]

# Independent 9% reference, not an interpolation of the missing C-56 motion.
history = PROJECT / "assets/logs/sensor_design/2026-12-21_sensor_link_152"
obj = json.loads((history / "motorbench-MXULF090300120-2996784262-3-1.json").read_text())
meta, data = recover(obj)
assert (meta["value"], meta["terminal"], meta["side"]) == (90, "PASS", 1)
states = [s for _,s in obj["states"] if s["sel"] == obj["sel"]]
t0 = next(s["edge"] for s in states if s["index"] == 1)
past = [[p["enc"]-t0, p["count_L"]-int(states[0]["counts"][0])]
        for p in (dict(zip(FIELDS, row, strict=True)) for row in data[:5])]
assert past == [[55,6],[155,39],[255,81],[355,121],[455,163]]
print("C-56 ADC windows", windows)
print("C-56 encoder reports", reports, "152", past)

out = io.StringIO()
writer = csv.DictWriter(out, fieldnames=list(dict.fromkeys(k for r in log for k in r)), lineterminator="\n")
writer.writeheader()
writer.writerows(sorted(log, key=lambda r:r["t_ms"]))
payload = json.dumps(dict(windows=windows, enc=enc, reports=reports, past=past), separators=(",",":"))
page = HERE / "timeline.html"
text = page.read_text()
new, n = re.subn(r"^const data = .*;$", f"const data = {payload};", text, flags=re.M)
assert n == 1
csv_path = HERE / "startup.csv"
if "--write" in sys.argv:
    csv_path.write_text(out.getvalue())
    page.write_text(new)
assert csv_path.read_text() == out.getvalue() and page.read_text() == new
print("PASS", len(log), "rows, timeline matches")
