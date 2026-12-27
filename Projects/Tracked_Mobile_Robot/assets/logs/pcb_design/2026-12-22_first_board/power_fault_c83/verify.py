"""C-83. Compare archived observations with software reactions. No hardware access."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PROJECT = HERE.parents[4]
PLAN = PROJECT / "docs/plans/2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md"
sys.path[:0] = [str(BASE), str(PROJECT / "04_PC_Serial_Control/tools")]
from sensor_quality_c74.verify import K1, checked
from temperature_c34.replay import read_part
from k1_voltage import HIGH_ENTER, LOW_ENTER, VoltageMonitor
from monitor_c46 import add_temperatures

# Number of complete post-reset starts, not the number of USB recording files.
TRIALS = {
    "C-49c": ("air_recovery_c49c/usb", 2),
    "C-51": ("motor_supply_c51/usb", 1),
    "C-52": ("air_left_c52/usb", 4),
    "C-68": ("air_right_c68/usb", 2),
    "C-78": ("adc_raw_c78/sensor", 1),
}


def rail_boot(trial, boot, frames):
    actual, swapped = VoltageMonitor(), VoltageMonitor()
    counts = Counter()
    high_seen = False
    below_ms = low_ms = None
    for index, m in enumerate(frames, 1):
        seq, ms, up, down = map(int, m.groups()[:4])
        assert seq == index and ms == int(frames[0][2]) + (index-1)*100
        a = actual.update(seq, ms, up, down)
        b = swapped.update(seq, ms, down, up)
        assert (a.state, a.reason or "-") == (m[5].decode(), m[6].decode()), (trial, boot, seq, a)
        counts[a.state] += 1
        if a.state == "J7_ONLY" and (b.state, b.reason) == ("REVIEW", "j8_only"):
            counts["detected"] += 1
        if a.state in ("BOTH_HIGH", "BOTH_LOW"):
            assert b.state == a.state, (trial, boot, seq, b)
        if a.state == "BOTH_HIGH":
            assert below_ms is None, "multiple high intervals need separate analysis"
            high_seen = True
        if high_seen and down < HIGH_ENTER and below_ms is None:
            below_ms = ms
        if below_ms is not None and down <= LOW_ENTER and low_ms is None:
            low_ms = ms
    assert counts["J7_ONLY"] == counts["detected"]
    assert (below_ms is None) == (low_ms is None)
    return dict(trial=trial, boot=boot, frames=len(frames), initial_j8_uv=int(frames[0][4]),
                both_low=counts["BOTH_LOW"], j7_only=counts["J7_ONLY"],
                both_high=counts["BOTH_HIGH"], simulated_swap_j7_only_to_review=counts["detected"],
                j8_below_10v_ms=below_ms, j8_at_most_50mv_ms=low_ms,
                observed_interval_ms=None if low_ms is None else low_ms-below_ms)


def rails():
    for trial, (rel, starts) in TRIALS.items():
        lines, _ = checked(BASE / rel)
        boots, prefix = [], 0
        for line in lines:
            if line.startswith(b"ENC_SELF_TEST,"):
                boots.append([])
            if b"K1," in line:
                m = K1.fullmatch(line)
                assert m, (trial, line)
                if not boots:
                    prefix += 1
                else:
                    boots[-1].append(m)
        # C-78 begins in the previous boot. Exclude the partial pre-download interval.
        assert prefix == (417 if trial == "C-78" else 0) and len(boots) == starts
        for number, frames in enumerate(boots, 2 if prefix else 1):
            yield rail_boot(trial, number, frames)


def sensors():
    folder = BASE / "temperature_c34"
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, rel = line.split()
        assert sha256((folder / rel).read_bytes()).hexdigest() == digest
    # part02 starts after a gap. Never splice times or carry the last value across it.
    for part, label in ((1, "part01"), (3, "recheck")):
        temps, current = read_part(part)
        assert all(r["valid"] == "1" and r["voltage_status"] == "ok" for r in current)
        result = dict(segment=label, current_frames=len(current), temperature_frames=len(temps))
        for pin, key in (("j3", "pc0_pin_v"), ("j4", "pc1_pin_v")):
            volts = [float(r[key]) for r in current]
            result[pin+"_first_100_mean_v"] = f"{mean(volts[:100]):.6f}"
            result[pin+"_last_100_mean_v"] = f"{mean(volts[-100:]):.6f}"
        outside = {"j5": [], "j6": []}
        for t in temps:
            assert t["observed_blocks"] == 10
            row = dict(ms=t["board_ms"])
            add_temperatures(row, [round(float(t[p+"_counts"])*100) for p in ("pc2","pc3")])
            for pin, raw in (("j5", "pc2"), ("j6", "pc3")):
                if t[raw+"_status"] == "nominal":
                    assert abs(row[pin+"_c"] - float(t[raw+"_nominal_c"])) < 0.00006
                else:
                    assert row[pin+"_status"] == "outside_rt_table" and pin+"_c" not in row
                    outside[pin].append(t["seq"])
        assert outside["j5"] == (list(range(10, 1811, 10)) if part == 1 else [])
        assert not outside["j6"]
        if part == 1:
            assert float(temps[180]["pc2_counts"]) == 3403.59
            assert round(float(temps[237]["pc3_nominal_c"]), 2) == 6.15
        yield dict(**result, pc_replay_j5_outside=len(outside["j5"]),
                   pc_replay_j6_outside=len(outside["j6"]))


def verify_scope():
    plan = PLAN.read_text().split("### 7.3 ", 1)[1].split("### 7.4 ", 1)[0]
    topics = [s.split("|")[1].strip() for s in plan.splitlines() if s.startswith("| ")][2:]
    table = (HERE / "README.md").read_text()
    mapped = [(int(s.split("|")[1]), s.split("|")[2].strip()) for s in table.splitlines()
              if s.startswith("| ") and s.split("|")[1].strip().isdigit()]
    assert len(topics) == 14 and mapped == list(enumerate(topics, 1)), "recheck §7.3 coverage"


def main():
    if not __debug__ or sys.argv[1:] not in ([], ["--write"]):
        sys.exit("usage: python3 -B verify.py [--write]")
    verify_scope()
    assert (HIGH_ENTER, LOW_ENTER) == (10_000_000, 50_000)
    rows = list(rails())
    for name, items in (("rails.csv", rows), ("sensors.csv", list(sensors()))):
        stream = StringIO()
        writer = csv.DictWriter(stream, fieldnames=items[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(items)
        path = HERE / name
        if "--write" in sys.argv:
            path.write_bytes(stream.getvalue().encode())
        assert path.read_bytes() == stream.getvalue().encode(), name
    print("C-83: 14 topics mapped, 2 C-34 segments and", len(rows), "boots replayed")
    print({k:sum(r[k] for r in rows) for k in ("frames", "j7_only", "both_high", "both_low")})


if __name__ == "__main__":
    main()
