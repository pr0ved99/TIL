"""C-74. Audit archived USB report cadence, ranges and stationary windows. Offline only."""
import csv
from fractions import Fraction
import gzip
from hashlib import sha256
from io import StringIO
from itertools import pairwise
import json
from math import sqrt
from pathlib import Path
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_current_adc import read_current
from export_sensor_link import K1, SENSOR, diagnostics
from export_temperature_adc import FRAME as TEMP
from monitor_c46 import AIR48, TABLE, ntc_temperature, pc_ms, replay

# Current anchors come from one continuous frame sequence per boot. C-60 starts late.
CAPTURES = {
    "C-45": "imu_c45/run2", "C-46": "monitor_c46", "C-51": "motor_supply_c51/usb",
    "C-60": "air_after_c60/usb", "C-61": "air_right_c61/usb",
    "C-63": "air_right_c63/usb", "C-68": "air_right_c68/usb",
}
PINS = ("J3", "J4", "J5", "J6", "J7", "J8", "VREFINT")
MOTION = ("left_pwm_permille", "right_pwm_permille", "left_cps", "right_cps")
# Only the damaged groups already documented in the source reports may be absent.
MISSING = {("C-60", 2): (890, 5300), ("C-63", 1): (1571, 8169)}


def checked(folder):
    root = folder if (folder / "SHA256SUMS").exists() else folder.parent
    hashes = {name: digest for digest, name in (s.split() for s in (root / "SHA256SUMS").read_text().splitlines())}
    for name in ("raw.bin", "reads.time.gz", "rx.time", "status.jsonl"):
        p = folder / name
        assert sha256(p.read_bytes()).hexdigest() == hashes[str(p.relative_to(root))], p
    raw = (folder / "raw.bin").read_bytes()
    with gzip.open(folder / "reads.time.gz", "rt") as f:
        assert sum(int(line.split()[1]) for line in f) == len(raw)
    timing = (folder / "rx.time").read_text().splitlines()[1:-1]
    # Ignore the last unterminated fragment only. An embedded CR is part of a bad line.
    parts = raw.split(b"\n")
    assert not parts[-1].startswith((b"CURRENT_ADC", b"K1,", b"TEMP_AVG"))
    assert len(timing) == len(parts) - 1
    return [p + b"\n" for p in parts[:-1]], [pc_ms(t.split()[0]) for t in timing]


def inferred_counts(uv, current):
    """Undo only the rounded K1 message conversion, never the averaging of 200 scans."""
    ref = round(float(current["vrefint_counts"]) * 100)
    scale = Fraction(33 * current["vrefint_cal_counts"] * 727208, 4095 * ref)
    code = round(uv / scale)
    # More than 1 µV per 0.01 count guarantees uniqueness. Firmware rounds ties to even.
    assert scale > 1 and 0 <= code <= 409500 and round(code * scale) == uv
    return code / 100


def audit_boot(trial, boot, lines, rx, offset, joined, codes):
    adc = read_current(lines)  # rejects current gaps, clock errors, invalid VDDA and calibration
    first, last = adc[0]["seq"], adc[-1]["seq"]
    expected = set(range(first, last + 1))
    due = {s for s in expected if s % 10 == 0}
    assert len(expected) == len(adc) and (first == 192 if (trial, boot) == ("C-60", 1) else first == 1)
    bad, line_no = MISSING.get((trial, boot), (None, None))
    diag = diagnostics(lines)
    usb = [int(m[1]) for line in lines if (m := SENSOR.fullmatch(line))]
    broken_link = [n + offset for n, line in enumerate(lines, 1)
                   if line.startswith(b"SENSOR_LINK,") and not SENSOR.fullmatch(line)]
    assert broken_link == ([4989] if (trial, boot) == ("C-68", 1) else [])
    assert usb and not max(usb) and not max(d["lost"] for d in diag)
    assert len({d["ore"] for d in diag}) == 1
    k1, temp = {}, {}
    damaged = []
    for n, line in enumerate(lines, 1):
        if line.startswith((b"K1,", b"TEMP_AVG,")):
            reading = K1.fullmatch(line) or TEMP.fullmatch(line)
            if not reading:
                assert n + offset == line_no and f"seq={bad},".encode() in line
                damaged.append(n + offset)
                continue
            seq, ms, a, b = map(int, reading.groups()[:4])
            target = k1 if reading.re is K1 else temp
            assert seq in expected and seq not in target
            cur = adc[seq - first]
            assert ms == cur["board_ms"] and cur["source_line"] < n
            assert seq == last or n < adc[seq - first + 1]["source_line"]
            target[seq] = (a, b)
    assert damaged == ([] if bad is None else [line_no])
    assert expected - k1.keys() == expected.intersection([bad])
    assert due - temp.keys() == due.intersection([bad]) and temp.keys() <= due
    # Exclude a leading partial average even if a valid TEMP_AVG frame is on the wire.
    full = {s for s in due if s - first >= 9}
    assert set(joined) == k1.keys()
    assert {s for s, r in joined.items() if "temp_ms" in r} == full & temp.keys()
    for a in adc:
        seq = a["seq"]
        for key, pin in (("J3", "pc0"), ("J4", "pc1"), ("VREFINT", "vrefint")):
            codes[key].append(float(a[pin + "_counts"]))
        if seq in k1:
            row = joined[seq]
            assert row["ms"] == a["board_ms"]
            for pin, uv in zip(("J7", "J8"), k1[seq], strict=True):
                assert row[pin.lower() + "_v"] == uv / 1e6
                codes[pin].append(inferred_counts(uv, a))
            for key, pin in (("J3", "pc0"), ("J4", "pc1")):
                assert row[key.lower() + "_v"] == float(a[pin + "_pin_v"])
            row["vdda_v"] = float(a["vdda_v"])
        if seq in temp:
            assert seq in joined
            row = joined[seq]
            for pin, raw in zip(("J5", "J6"), temp[seq], strict=True):
                assert 0 <= raw <= 409500
                codes[pin].append(raw / 100)
                if seq in full:
                    assert row[pin.lower() + "_counts"] == raw / 100
                    assert row[pin.lower() + "_status"] == "ok"
    intervals = [b - a for a, b in pairwise(rx[r["source_line"] - 1] for r in adc)]
    assert min(intervals) >= 0
    vdda = [float(a["vdda_v"]) * 1000 for a in adc]
    return dict(trial=trial, boot=boot, first_seq=first, last_seq=last,
                first_ms=adc[0]["board_ms"], last_ms=adc[-1]["board_ms"],
                due_100ms=len(expected), current=len(adc), k1=len(k1), joined=len(joined),
                due_1s=len(due), temp=len(temp), full_due=len(full), full_used=len(full & temp.keys()),
                missing_seq=bad, broken_line=line_no, pc_min_ms=min(intervals), pc_max_ms=max(intervals),
                pc_mean_ms=mean(intervals), vdda_min_mv=min(vdda), vdda_max_mv=max(vdda),
                link_bad_line=broken_link[0] if broken_link else None, sensor_links=len(usb),
                link_diags=len(diag), usb_err_max=max(usb), queue_lost_max=max(d["lost"] for d in diag),
                uart_ore_first=diag[0]["ore"], uart_ore_last=diag[-1]["ore"])


def quiet_window(rows, state, seconds, before=None):
    # Only whole nonoverlapping one-second reports, with both zero PWM and zero CPS.
    # Use the earliest eligible low window or the final eligible powered window.
    width = seconds * 10
    ends = sorted((s for s in rows if s % 10 == 0), reverse=state != "BOTH_LOW")
    for end in ends:
        if end < width or (before is not None and rows[end]["ms"] > before - 200):
            continue
        start = end - width + 1
        span = [rows.get(s) for s in range(start, end + 1)]
        if all(r and r["k1"] == state and r.get("pair") == "MATCH" and
               r.get("usb_err") == 0 and all(r.get(k) == 0 for k in MOTION) for r in span):
            assert sum("temp_ms" in r for r in span) == seconds
            return span
    raise AssertionError((state, seconds, before))


def stats(trial, boot, state, span, traces):
    trace = {}
    for channel in (*PINS[:6], "VDDA"):
        thermal = channel in ("J5", "J6")
        key = channel.lower() + ("_c" if thermal else "_v")
        values = [r[key] * (1 if thermal else 1000) for r in span if key in r]
        assert len(values) == len(span) // (10 if thermal else 1)
        center = mean(values)
        width = 1 if thermal else 10
        groups = [values[j:j + width] for j in range(0, len(values), width)]
        trace[channel] = [round(mean(group), 6) for group in groups]
        # Equal-size groups. Separate within-second spread from changes of the baseline.
        within = None if thermal else sqrt(mean(stdev(group)**2 for group in groups))
        shift = None
        if len(groups) >= 10:
            shift = mean(values[-5*width:]) - mean(values[:5*width])
        yield dict(trial=trial, boot=boot, state=state, first_seq=span[0]["seq"], last_seq=span[-1]["seq"],
                   channel=channel, unit="degC" if thermal else "mV", n=len(values), mean=center,
                   sd=stdev(values), minimum=min(values), maximum=max(values), pp=max(values)-min(values),
                   max_abs=max(abs(v - center) for v in values), within_1s_sd=within, last5_minus_first5=shift)
    traces.append(dict(trial=trial, boot=boot, state=state, start=span[0]["seq"],
                       end=span[-1]["seq"], series=trace))


def analyze():
    coverage, noise, traces = [], [], []
    codes = {pin: [] for pin in PINS}
    for trial, name in CAPTURES.items():
        folder = ROOT / name
        lines, rx = checked(folder)
        rows, _ = replay(folder)
        bounds = [0] + [n for n, line in enumerate(lines) if line.startswith(b"ENC_SELF_TEST,")] + [len(lines)]
        parts = [(a, b) for a, b in pairwise(bounds) if any(l.startswith(b"CURRENT_ADC,") for l in lines[a:b])]
        assert {r["boot"] for r in rows} == set(range(1, len(parts) + 1))
        for boot, (a, b) in enumerate(parts, 1):
            joined = {r["seq"]: r for r in rows if r["boot"] == boot}
            assert len(joined) == sum(r["boot"] == boot for r in rows)
            coverage.append(audit_boot(trial, boot, lines[a:b], rx[a:b], a, joined, codes))
            if boot == 1 and trial != "C-60":
                low = quiet_window(joined, "BOTH_LOW", 30)
                noise.extend(stats(trial, boot, "BOTH_LOW", low, traces))
            if trial == "C-51":
                for state, seconds in (("J7_ONLY", 8), ("BOTH_HIGH", 4)):
                    noise.extend(stats(trial, boot, state, quiet_window(joined, state, seconds), traces))
            if boot == 2:
                event, = [m for line in lines[a:b] if (m := AIR48.fullmatch(line))]
                on = int(event[4])
                assert int(event[5]) - on == 5000
                # Only the 100 ms blocks entirely inside the reported PWM interval.
                drive = [r for r in joined.values() if on + 100 <= r["ms"] <= on + 5000]
                assert len(drive) == 49 and all(r["k1"] == "BOTH_HIGH" for r in drive)
                high = quiet_window(joined, "BOTH_HIGH", 10, on)
                assert 200 <= on - high[-1]["ms"] < 1200
                noise.extend(stats(trial, boot, "BOTH_HIGH", high, traces))
    ranges = []
    for pin, values in codes.items():
        thermal = pin in ("J5", "J6")
        ranges.append(dict(channel=pin, source="K1_inverse" if pin in ("J7", "J8") else "USB",
                           period_ms=1000 if thermal else 100, n=len(values), min_counts=min(values),
                           max_counts=max(values), low_rail=values.count(0), high_rail=values.count(4095),
                           outside_table=sum(ntc_temperature(v, 10000, TABLE) is None for v in values)
                           if thermal else None))
    return {"coverage": coverage, "ranges": ranges, "stationary": noise}, traces


def render(rows):
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in row.items()})
    return stream.getvalue()


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--write"]):
        sys.exit("usage: python3 -B verify.py [--write]")
    result, traces = analyze()
    files = {name + ".csv": render(rows) for name, rows in result.items()}
    template = (HERE / "template.html").read_text()
    files["stationary.html"] = template.replace("/*WINDOWS*/[]", json.dumps(traces, separators=(",", ":")))
    for name, text in files.items():
        path = HERE / name
        if "--write" in sys.argv:
            path.write_text(text)
        assert path.read_text() == text, name
        print(name, "verified")
    print({key: sum(r[key] for r in result["coverage"])
           for key in ("due_100ms", "current", "k1", "joined", "due_1s", "temp", "full_due", "full_used")})
