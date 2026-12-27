"""C-72 offline replay. No hardware or network access, no calibration written."""
import csv
from hashlib import sha256
from io import BytesIO, StringIO
from itertools import groupby
from math import log
from pathlib import Path
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_adc_blocks import load_ntc_table, ntc_temperature
from export_temperature_adc import read_temperature
from monitor_c46 import replay

# SEMITEC JT p.9, 103JT column in ohms, restricted to the project interval.
RT = [(0, 27700), (10, 18070), (20, 12110), (25, 10000), (30, 8301),
      (40, 5811), (50, 4147), (60, 3011), (70, 2224), (80, 1668),
      (85, 1451), (90, 1267), (100, 975.3)]
TABLE = load_ntc_table()
PINS = {"J5": "pc2_counts", "J6": "pc3_counts"}
DRIVES = [("C-60", "air_after_c60", "L", "done"),
          ("C-61", "air_right_c61", "R", "reverse"),
          ("C-63", "air_right_c63", "R", "reverse"),
          ("C-68", "air_right_c68", "R", "done")]


def checked(name):
    folder = ROOT / name
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, rel = line.split()
        assert sha256((folder / rel).read_bytes()).hexdigest() == digest, rel
    return folder


def frames(folder):
    raw = (folder / "raw.bin").read_bytes()
    return read_temperature(BytesIO(raw[:raw.rindex(b"\n") + 1]))


def reference(ohms):
    for (a, ra), (b, rb) in zip(RT, RT[1:]):
        if rb <= ohms <= ra:
            w = (log(ra) - log(ohms)) / (log(ra) - log(rb))
            return a * (1 - w) + b * w
    return None


def check_conversion():
    assert TABLE == RT
    worst = 0
    valid = 0
    for code in range(409501):  # All two-decimal 12-bit means, including the rails.
        expected = reference(10000 * code / (409600 - code))
        actual = ntc_temperature(code / 100, 10000, TABLE)
        assert (expected is None) == (actual is None), code
        if expected is not None:
            worst = max(worst, abs(actual - expected))
            valid += 1
    assert worst < 1e-9
    print(f"Conversion: {valid}/409501 in range, worst implementation difference {worst:.2g} C")
    for t, ohms in (RT[0], RT[-1]):
        code = 4096 * ohms / (10000 + ohms)
        print(f"{t} C endpoint: {code:.6f} -> {code:.2f}, result",
              ntc_temperature(round(code, 2), 10000, TABLE))


def resistor_rows():
    folder = checked("temperature_c33")
    fit = {}
    with (folder / "runs.csv").open() as f:
        runs = list(csv.DictReader(f))
    assert [(r["connector"], int(r["ohm"])) for r in runs] == [
        (j, r) for r in (9940, 4150, 1661) for j in PINS]
    for run in runs:
        j, r = run["connector"], int(run["ohm"])
        data = frames(folder / run["run"])[2:12]
        assert [a["seq"] for a in data] == list(range(30, 121, 10))
        assert all(a["observed_blocks"] == 10 for a in data)
        assert all(b["board_ms"] - a["board_ms"] == 1000 for a, b in zip(data, data[1:]))
        pin = PINS[j]
        other = PINS["J6" if j == "J5" else "J5"]
        assert all(ntc_temperature(a[other], 10000, TABLE) is None for a in data)
        codes = [float(a[pin]) for a in data]
        center = mean(codes)
        if r == 9940:
            fit[j] = r * (4096 - center) / center
        target = reference(r)
        # Meter-only scenario, no assertion about the actual lead/TCR/contact errors.
        limit = r * .01 + 2 * (1 if r < 2000 else 10)
        bound = max(abs(reference(r + sign * limit) - target) for sign in (-1, 1))
        result = dict(run=run["run"], channel=j, role="fit" if r == 9940 else "check",
                      ohm=r, ref_c=target, counts=center, candidate_ohm=fit[j],
                      meter_only_ohm=limit, meter_only_c=bound)
        for method, pullup in (("nominal", 10000), ("candidate", fit[j])):
            values = [ntc_temperature(c, pullup, TABLE) for c in codes]
            result.update({method + "_mean_c": mean(values),
                           method + "_sd_c": stdev(values),
                           method + "_bias_c": mean(values) - target,
                           method + "_max_abs_c": max(abs(t - target) for t in values)})
        yield result


def check_sensors():
    folder = checked("temperature_c34")
    first, second, again = [frames(folder / name) for name in ("part01", "part02", "recheck")]
    assert [len(first), len(second), len(again)] == [240, 59, 72]
    assert (first[-1]["seq"], second[0]["seq"], second[0]["observed_blocks"]) == (2400, 2550, 9)
    full = first + second[1:]
    assert all(r["observed_blocks"] == 10 for r in full + again)
    installed = frames(checked("sensors_c36"))
    assert len(installed) == 62 and all(r["observed_blocks"] == 10 for r in installed)
    for j, pin in PINS.items():
        series = [(ntc_temperature(r[pin], 10000, TABLE), r["board_ms"]) for r in full]
        valid = [(t, ms) for t, ms in series if t is not None]
        if j == "J5":
            assert valid == series[181:] and len(valid) == len(full) - 181
        else:
            assert len(valid) == len(full)
        print(j, "C-34 max C at ms", max(valid), "min", min(valid))
        for name, data in (("C-34 recheck", again), ("C-36", installed)):
            temps = [ntc_temperature(r[pin], 10000, TABLE) for r in data]
            assert None not in temps
            assert all(b["board_ms"] - a["board_ms"] == 1000 for a, b in zip(data, data[1:]))
            print(j, name, len(temps), f"mean {mean(temps):.4f} C, max 1 s change",
                  f"{max(abs(b-a) for a, b in zip(temps, temps[1:])):.4f} C")
    supply, _ = replay(checked("motor_supply_c51") / "usb")
    low = next(list(g) for k, g in groupby(supply, lambda a: a["k1"]) if k == "BOTH_LOW")
    pairs = [a["j5_c"] - a["j6_c"] for a in low if "temp_ms" in a]
    assert len(pairs) == 164
    print(f"C-51 first low, J5 - J6: {mean(pairs):+.4f} C")


def drive_rows():
    for trial, folder, side, reason in DRIVES:
        usb = checked(folder) / "usb"
        line, = (s for s in (usb / "raw.bin").read_bytes().splitlines() if s.startswith(b"AIR48,"))
        log = dict(x.split("=") for x in line.decode().split(",")[1:])
        assert log["tag"].startswith("MXU" + side + "F090") and log["reason"] == reason
        on, off = int(log["on"]), int(log["off"])
        assert off - on == 5000
        rows, _ = replay(usb)
        # 26 consecutive reports. Two straddle the PWM edges and are not averaged.
        data = [a for a in rows if a["boot"] == 2 and on-11000 < a["ms"] <= off+11000]
        assert all(a["k1"] == "BOTH_HIGH" for a in data)
        assert len({a["issues"] for a in data}) == 1
        assert all(b["seq"]-a["seq"] == 1 and b["ms"]-a["ms"] == 100 for a, b in zip(data, data[1:]))
        temp = [a for a in data if "temp_ms" in a and a["ms"] > on-10000]
        assert len(temp) == 26 and all(b["ms"]-a["ms"] == 1000 for a, b in zip(temp, temp[1:]))
        before = [a for a in temp if a["ms"] <= on]
        during = [a for a in temp if on+1000 <= a["ms"] <= off]
        after = [a for a in temp if a["ms"] >= off+1000]
        assert list(map(len, (before, during, after))) == [10, 4, 10]
        row = dict(trial=trial, side=side, stop_reason=reason, on_ms=on, off_ms=off)
        for label, window in (("pre", before), ("run", during), ("post", after)):
            row[label + "_first_seq"] = window[0]["seq"]
            for key in ("j5_c", "j6_c"):
                row[label + "_" + key] = mean(a[key] for a in window)
        row["pre_j5_minus_j6_c"] = row["pre_j5_c"] - row["pre_j6_c"]
        for key in ("j5_c", "j6_c"):
            row["post_minus_pre_" + key] = row["post_" + key] - row["pre_" + key]
        yield row


def compare(name, source):
    rows = list(source)
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in row.items()})
    path = HERE / name
    if "--write" in sys.argv:
        path.write_text(stream.getvalue())
    assert stream.getvalue() == path.read_text(), name
    print(f"{name}: {len(rows)} rows verified")


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--write"]):
        sys.exit("usage: python3 -B verify.py [--write]")
    check_conversion()
    compare("resistors.csv", resistor_rows())
    check_sensors()
    compare("motor.csv", drive_rows())
