"""Offline check of C-59. Never connects to the robot."""
from bisect import bisect_right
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

ENC = re.compile(rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", re.M)
# Only the second set has operator-supplied labels.
BUTTONS = ("M1A", "M1B", "M2A", "M2B")


def bursts(raw):
    """Find periods with consecutive moving encoder intervals on either timer."""
    samples = [tuple(map(int, match)) for match in ENC.findall(raw)]
    assert samples[0][0] == 1
    run = []
    for a, b in zip(samples, samples[1:]):
        assert b[0] == a[0] + 1 and 100 <= b[1] - a[1] <= 108
        # Same signs as encoder_sample_and_publish. No counter wraps in C-59.
        dl, dr = a[2] - b[2], b[3] - a[3]
        assert max(abs(dl), abs(dr)) < 32768
        if dl or dr:
            run.append((a[1], b[1], dl, dr))
        elif run:
            yield run
            run = []
    assert not run, "capture ended during motion"


def measure(folder, button, run, adc, times, status):
    start, end = run[0][0], run[-1][1]
    ref = [r for r in adc if start - 2200 < r["board_ms"] <= start - 200]
    assert len(ref) == 20
    # All 100 ms blocks that end inside this burst, including its onset.
    blocks = adc[bisect_right(times, start):bisect_right(times, end)]
    i = (len(run) - 10) // 2
    middle = run[i:i + 10]
    central = [adc[bisect_right(times, t) - 1] for _, t, _, _ in middle]
    assert len({r["seq"] for r in central}) == 10
    assert all(0 <= v[1] - r["board_ms"] < 100 for v, r in zip(middle, central))
    duration = middle[-1][1] - middle[0][0]
    result = dict(capture=folder, button=button, start_ms=start, end_ms=end,
                  zero_from=ref[0]["seq"], zero_to=ref[-1]["seq"],
                  center_from=central[0]["seq"], center_to=central[-1]["seq"])
    for channel, pin in (("j3", "pc0_pin_v"), ("j4", "pc1_pin_v")):
        zero = mean(float(r[pin]) for r in ref)
        result[channel + "_center_A"] = round((mean(float(r[pin]) for r in central) - zero) / .044, 5)
        first = [(float(r[pin]) - zero) / .044 for r in blocks[:4]]
        result[channel + "_first4_signed_absmax_A"] = round(max(first, key=abs), 5)
    wifi = [r for r in status if start < r["encoder_t_ms"] <= end]
    assert wifi and all(r["encoder_valid"] and r["pair41"]["state"] == "MATCH" for r in wifi)
    for col, name, speed in [(2, "tim3", "left_cps"), (3, "tim5", "right_cps")]:
        result[name + "_counts"] = sum(v[col] for v in run)
        cps = round(1000 * sum(v[col] for v in middle) / duration)
        result[name + "_center_cps"] = cps
        # Verify the whole idle channel, not just its net displacement.
        if cps == 0:
            assert all(v[col] == 0 for v in run) and all(r[speed] == 0 for r in wifi)
        else:
            assert any(r[speed] * cps > 0 for r in wifi)
    result["wifi_samples"] = len(wifi)
    return result


def check_capture(folder, boot_id, total, polls, issue):
    path = HERE / folder
    raw = (path / "raw.bin").read_bytes()
    with gzip.open(path / "reads.time.gz", "rt") as reads:
        assert sum(int(line.split()[1]) for line in reads) == len(raw)
    rows, audit = replay(path)
    assert len(rows) == total and audit.issues == 1 and issue in audit.problem
    http = [json.loads(s) for s in (path / "status.jsonl").read_text().splitlines()]
    assert len(http) == polls and all(r["left_pwm"] == r["right_pwm"] == 0 for r in http)
    timeouts = (path / "wifi.log").read_text().splitlines()
    assert len(timeouts) == (22 if folder == "usb" else 14)
    assert all(line.endswith("timed out") for line in timeouts)
    status = [r for r in http if r["boot_id"] == boot_id]
    if folder == "usb2":
        last = status[-1]
        assert last["reason"] == "ESTOP_ACTIVE" and last["k1"]["state"] == "BOTH_LOW"
        assert last["left_cps"] == last["right_cps"] == 0
    # Each capture includes a board restart BEFORE the selected movements.
    part = raw.rsplit(b"ENC_SELF_TEST", 1)[1]
    part = part[:part.rindex(b"\n") + 1]
    adc = read_current(part.splitlines(keepends=True))
    times = [r["board_ms"] for r in adc]
    assert adc[0]["seq"] == 1 and len(adc) == (813 if folder == "usb" else 1522)
    groups = list(bursts(part))
    short = [r for r in groups if len(r) < 10]
    assert short == ([] if folder == "usb" else [[(69611, 69711, 1, 1)]])
    runs = [r for r in groups if len(r) >= 10]
    labels = ("", "", "") if folder == "usb" else BUTTONS
    assert len(runs) == len(labels)
    return [measure(folder, label, run, adc, times, status) for label, run in zip(labels, runs)]


def compare_previous(data):
    """Compare central 10 intervals per button with the previous labeled bench run."""
    previous = HERE.parents[2] / "sensor_design/2026-12-17_sensor_link_90/run_intervals.csv"
    with previous.open() as f:
        rows = list(csv.DictReader(f))
    for row in data:
        button = row["button"]
        if not button:
            continue
        central = [r for r in rows if r["button"] == button and r["central"] == "1"]
        assert len(central) == 20 and all(int(r["dt_ms"]) == 100 for r in central)
        active, idle = ("left", "right") if button.startswith("M1") else ("right", "left")
        assert all(float(r[idle + "_cps"]) == 0 for r in central)
        old = mean(float(r[active + "_cps"]) for r in central[5:15])
        now = row["tim5_center_cps" if active == "left" else "tim3_center_cps"]
        assert old * now < 0 and abs(abs(now / old) - 1) < .01
        print(f"{button} center CPS {old:+.0f} -> {now:+d}")


def main():
    if not __debug__:
        sys.exit("Use Python without -O")
    for line in (HERE / "SHA256SUMS").read_text().splitlines():
        digest, filename = line.split()
        assert hashlib.sha256((HERE / filename).read_bytes()).hexdigest() == digest
    data = check_capture("usb", 1748612040, 2995, 1893, "trailing partial USB record")
    data += check_capture("usb2", 253579653, 2932, 1889, "malformed CURRENT_ADC")
    for row, sign in zip(data, (1, -1, 1, 1, -1, -1, 1)):
        m1 = not row["button"].startswith("M2")
        active, idle = ("j3", "j4") if m1 else ("j4", "j3")
        moving, still = ("tim5", "tim3") if m1 else ("tim3", "tim5")
        assert sign * row[active + "_center_A"] > .25 and abs(row[idle + "_center_A"]) < .01
        assert row[still + "_counts"] == 0 and -sign * row[moving + "_center_cps"] > 8000
    compare_previous(data)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(data[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    csv_path = HERE / "windows.csv"
    if sys.argv[1:] == ["--write"]:
        csv_path.write_text(buf.getvalue())
    assert csv_path.read_text() == buf.getvalue()
    print("C-59 OK: 7 bursts, M1/J3/TIM5 and M2/J4/TIM3, 3782 PWM reports at zero")


if __name__ == "__main__":
    main()
