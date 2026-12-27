"""C-76 SENSOR captures only. Read recorded files without opening either board."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from adc_budget_c75.verify import peaks
from adc_quality import FIELDS, PINS, Reader
from export_current_adc import read_current
from export_sensor_link import diagnostics, measurements
from monitor_c46 import replay


def window(folder, *, enabled):
    """Select the first 30 complete temperature windows after attachment."""
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        assert sha256((folder / name).read_bytes()).hexdigest() == digest, name
    adc = Reader()
    rows, audit = replay(folder, adc=adc)
    assert len(rows) == (380 if enabled else 360)
    assert audit.issues == (1 if enabled else 2) and audit.problem == "trailing partial USB record"
    raw = (folder / "raw.bin").read_bytes().split(b"\n")
    frames = [line + b"\n" for line in raw[:-1]]
    first = next(r["seq"] for r in rows if r["seq"] % 10 == 1)

    def boundary(seq):
        key = f"CURRENT_ADC,seq={seq},".encode()
        return next(i for i, line in enumerate(frames) if line.startswith(key))

    start, stop = boundary(first), boundary(first + 300)
    lines = frames[start:stop]
    block = measurements(lines)
    assert [r["seq"] for r in block] == list(range(first, first + 300))
    assert all(r["state"] == "BOTH_LOW" for r in block)
    assert sum(r["observed_blocks"] == 10 for r in block) == 30
    chosen = [r for r in rows if first <= r["seq"] < first + 300]
    assert [(r["seq"], r["ms"]) for r in chosen] == [(r["seq"], r["board_ms"]) for r in block]
    assert len({r["boot"] for r in rows}) == 1
    assert len({r["issues"] for r in chosen}) == 1
    assert all(r["imu"] == "OK" and r["usb_err"] == 0 for r in chosen)
    times = [r["ms"] for r in chosen]
    intervals = Counter(b - a for a, b in zip(times, times[1:]))
    reports = [json.loads(s) for s in (folder / "status.jsonl").read_text().splitlines()]
    assert reports and len({(r["boot_id"], r["pair41"]["stm"]) for r in reports}) == 1
    for r in reports:
        pair = r["pair41"]
        assert r["stm_connected"] and not r["stm_stale"] and r["startup_state"] == "READY"
        assert pair["mode"] == "SENSOR" and pair["state"] == "MATCH" and pair["drive"] is False
        assert r["reason"] == "ESTOP_ACTIVE" and r["k1"]["state"] == "BOTH_LOW"
        assert r["encoder_valid"] and all(r[k] == 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
        assert r["err"] == int(enabled) and r["drop"] == 0
    unpaired = [r["seq"] for r in chosen if r.get("mode") != "SENSOR" or r.get("drive") is not False]
    gaps = re.findall(rb"SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+)", b"".join(lines))
    diag = diagnostics(lines)
    assert len(diag) == 30 and intervals == {100: 299}
    assert gaps == [(b"3" if enabled else b"1", b"5")] * 300
    assert len(reports) == (253 if enabled else 239)
    # A latched USART1 overrun is already present on the first ON report.
    all_diag = diagnostics(frames)
    for d in all_diag:
        assert d["err"] == d["irq"] == d["ore"] == int(enabled)
        assert d["lost"] == d["q"] == 0
    enc = [line for line in lines if line.startswith(b"ENC,")]
    assert len(enc) == 300 and all(line.endswith(b",tim3=32768,tim5=2147483648\r\n") for line in enc)
    print(folder.name, "USB bytes and peaks (100 ms, 1 s)", peaks(folder))
    print("All pairs, replay warnings, Wi-Fi reports", len(rows), audit.issues, len(reports))
    print("Selected", first, first + 299, "IRQ intervals", dict(intervals), "unpaired", unpaired)
    print("Lines", dict(Counter(line.partition(b",")[0] for line in lines)))
    print("Poll, encoder maxima (ms)", *(max(map(int, column)) for column in zip(*gaps)))
    print("Link maxima", {k: max(r[k] for r in diag) for k in ("q", "lost", "err", "irq", "ore")})
    print("Window bytes", sum(map(len, lines)), "time ms", times[0], times[-1])
    if not enabled:
        assert not adc.events and first == 341 and unpaired == [350, 351]
        return
    assert first == 121 and not unpaired
    assert len(adc.events) == len(rows)
    for event, row in zip(adc.events, rows, strict=True):
        assert event["kind"] == "summary" and event["paired"] and event["dropped"] == 0
        assert all(event[k] == row[k] for k in ("boot", "seq", "ms"))
    events = [e for e in adc.events if first <= e["seq"] < first + 300]
    assert len(events) == 300 and sum(e["scans"] for e in events) == 60000
    assert all(e["timing"] == "ok" and e["missing"] == 0 for e in events)
    assert all(e["ndtr_before"] - e["ndtr_after"] == 28 for e in events)
    summaries = [line for line in lines if line.startswith(b"ADCQ1,")]
    assert len(summaries) == 300 and all(len(line) == 129 for line in summaries)
    for event, current in zip(events, read_current(lines), strict=True):
        for pin, adc_pin in (("j3", "pc0"), ("j4", "pc1"), ("vrefint", "vrefint")):
            assert event[pin + "_min"] <= float(current[adc_pin + "_counts"]) <= event[pin + "_max"]
    for pin in PINS:
        lo = min(e[pin + "_min"] for e in events)
        hi = max(e[pin + "_max"] for e in events)
        low = sum(e[pin + "_low"] for e in events)
        high = sum(e[pin + "_high"] for e in events)
        print(pin, "min/max, hits at 0/4095", lo, hi, low, high)
        assert high == 0 and low == {"j7": 23714, "j8": 12377}.get(pin, 0)
    return events


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    window(HERE / "sensor_off", enabled=False)
    selected = window(HERE / "sensor_on", enabled=True)
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(selected)
    csv_path = HERE / "summary_30s.csv"
    if sys.argv[1:] == ["--write"]:
        csv_path.write_bytes(output.getvalue().encode())
    assert csv_path.read_bytes() == output.getvalue().encode()
