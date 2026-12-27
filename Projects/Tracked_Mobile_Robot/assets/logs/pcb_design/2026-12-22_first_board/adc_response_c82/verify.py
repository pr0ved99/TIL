"""C-82. Model ideal ADC steps and audit recorded frame spacing, offline only."""
import csv
from io import StringIO
from itertools import pairwise
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
from adc_noise_c79.verify import DESIGN
from adc_quality_c77.verify import RANK, THERMAL
from sensor_quality_c74.verify import K1, TEMP, TABLE, checked, ntc_temperature
from export_current_adc import FRAME as CURRENT
from export_sensor_link import measurements

SCAN_US = 500
PULLUP_OHM = 10000
TABLE_OHM = dict(TABLE)


def blend(pin, start, end, old, n):
    """Ideal unquantized ADC mean. Linear channels have fixed gain and reference."""
    if pin not in THERMAL:
        return (old * start + (n - old) * end) / n

    def code(c):
        r = TABLE_OHM[c]
        return 4096 * r / (PULLUP_OHM + r)

    return ntc_temperature((old * code(start) + (n - old) * code(end)) / n,
                           PULLUP_OHM, TABLE)


def sweep(pin, start, end):
    n, limit = (2000, 2000) if pin in THERMAL else (200, 300)
    tol, guard = DESIGN[pin]
    # Last acquisition closes before rank 7 finishes its conversion. No DMA/ISR lag.
    tail_us = ((len(RANK) - RANK.index(pin) - 1) * (480 + 12) + 12) / 14
    delays = []
    for old in range(n):
        # Step after the preceding sample, through the first new sample inclusive.
        # old=0 also covers a step after this pin's last sample of the previous window.
        error = abs(blend(pin, start, end, old, n) - end)
        extra = n if error + guard > tol else 0
        upper_ms = ((n - old + extra) * SCAN_US + tail_us) / 1000
        delays.append(upper_ms)
    # Check all phases on both sides of the acceptance boundary.
    boundary = delays.index(max(delays))
    assert 0 < boundary < n
    assert all((abs(blend(pin, start, end, k, n) - end) <= tol - guard)
               == (k < boundary) for k in range(n))
    assert abs(blend(pin, start, end, 0, n) - end) < 1e-9
    assert abs(blend(pin, start, end, n, n) - start) < 1e-9
    assert max(delays) < 2 * n * SCAN_US / 1000
    return dict(pin=pin, unit="degC" if pin in THERMAL else "mV", start=start, end=end,
                tolerance=tol, guard=guard, phases=n, first_window_count=boundary,
                second_window_count=n-boundary, worst_old_samples=boundary,
                upper_ms=max(delays), target_ms=limit, remaining_ms=limit-max(delays))


def simulate():
    for pins, low, high in [(("J7", "J8"), 4000, 12600),
                            (("J3", "J4"), 1430, 1870), (THERMAL, 25, 50)]:
        for pin in pins:
            yield sweep(pin, low, high)
            yield sweep(pin, high, low)


def replay():
    """Host times come from individual lines. Never subtract host and MCU clocks."""
    lines, rx = checked(BASE / "adc_raw_c78/sensor")
    # Capture began mid-boot. Only the post-download boot has a self-test line.
    boot, = (i for i, line in enumerate(lines) if line.startswith(b"ENC_SELF_TEST,"))

    def index(seq):
        tag = f"CURRENT_ADC,seq={seq},".encode()
        i, = (i for i in range(boot, len(lines)) if lines[i].startswith(tag))
        return i

    first, stop = index(11), index(311)
    rows = measurements(lines[first:stop])
    assert [r["seq"] for r in rows] == list(range(11, 311))
    assert all(r["state"] == "BOTH_LOW" for r in rows)
    stamps = {r["seq"]: r["board_ms"] for r in rows}
    joined_at = {}
    for kind, pattern, step in (("K1", K1, 1), ("CURRENT_ADC", CURRENT, 1),
                                ("TEMP_AVG", TEMP, 10)):
        frames = [(int(m[1]), int(m[2]), rx[i]) for i in range(first, stop)
                  if (m := pattern.fullmatch(lines[i]))]
        assert [f[0] for f in frames] == list(range(10+step, 311, step))
        assert all(ms == stamps[seq] for seq, ms, _ in frames)
        board = [b[1]-a[1] for a, b in pairwise(frames)]
        host = [b[2]-a[2] for a, b in pairwise(frames)]
        assert set(board) == {100*step} and min(host) > 0
        # monitor_c46 completes the combined record when the K1 line arrives.
        if kind == "K1":
            joined_at = {seq: at for seq, _, at in frames}
        to_row = [joined_at[s] - at for s, _, at in frames]
        assert min(to_row) >= 0
        yield dict(message=kind, frames=len(frames), intervals=len(host),
                   mcu_period_ms=board[0], pc_min_ms=min(host), pc_median_ms=median(host),
                   pc_max_ms=max(host), pc_max_end_seq=frames[host.index(max(host))+1][0],
                   max_until_join_ms=max(to_row))


def main():
    if not __debug__ or sys.argv[1:] not in ([], ["--write"]):
        sys.exit("usage: python3 -B verify.py [--write]")
    phases = list(simulate())
    assert len(phases) == 12 and sum(r["phases"] for r in phases) == 9600
    for name, rows in (("ideal_steps.csv", phases), ("observed_spacing.csv", list(replay()))):
        out = StringIO()
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in row.items()})
        file = HERE / name
        if "--write" in sys.argv:
            file.write_text(out.getvalue(), encoding="utf-8")
        assert file.read_text(encoding="utf-8") == out.getvalue(), name
    print("C-82: 9600 ideal phases and 630 C-78 frames checked. H09 unmeasured.")


if __name__ == "__main__":
    main()
