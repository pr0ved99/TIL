"""Review paired J7/J8 bench readings from one ADC log and an explicit sequence range.

Board 1, U2 conducting, existing PA4/PB0 wiring and calibration only.
The caller supplies the operating condition. Do not infer relay state from voltage.
"""
import argparse
import csv
from decimal import Decimal
import json
from pathlib import Path
from statistics import mean
import sys

from compare_common_voltage import CAL, UP, DOWN
from export_adc_blocks import add_pin_voltages, read_capture


def summarize(path, first, last):
    if first < 0 or last < first:
        raise ValueError("invalid inclusive sequence range")
    rows = read_capture(path)
    for i, r in enumerate(rows):
        if r["message"] != "ADC_BLOCK" or r["valid"] != "1":
            raise ValueError(f"expected valid ADC blocks, check line {i+1}")
        if (int(r["seq"]) != int(rows[0]["seq"]) + i
                or int(r["board_ms"]) != int(rows[0]["board_ms"]) + i * 100):
            raise ValueError(f"discontinuity or restart at line {i+1}")
    window = [r for r in rows if first <= int(r["seq"]) <= last]
    if len(window) != last - first + 1:
        raise ValueError("capture does not cover both endpoints")
    cal = json.loads(CAL.read_text(encoding="utf-8"))["vrefint_cal_counts"]
    add_pin_voltages(window, cal, k1_u2_on=True)
    if any(r["voltage_status"] != "ok" for r in window):
        raise ValueError("missing reference in selected window")
    front = [Decimal(r[UP]) for r in window]
    rear = [Decimal(r[DOWN]) for r in window]
    diff = [(a - b) * 1000 for a, b in zip(front, rear)]
    return dict(source=path.name, first_seq=first, last_seq=last, blocks=len(window),
                first_board_ms=window[0]["board_ms"], last_board_ms=window[-1]["board_ms"],
                j7_min_v=min(front), j7_mean_v=round(mean(front), 6), j7_max_v=max(front),
                j8_min_v=min(rear), j8_mean_v=round(mean(rear), 6), j8_max_v=max(rear),
                j7_minus_j8_min_mv=round(min(diff), 3), j7_minus_j8_mean_mv=round(mean(diff), 3),
                j7_minus_j8_max_mv=round(max(diff), 3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="ADC_BLOCK only, one uninterrupted recording")
    parser.add_argument("first_seq", type=int)
    parser.add_argument("last_seq", type=int)
    args = parser.parse_args()
    try:
        result = summarize(args.log, args.first_seq, args.last_seq)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    writer = csv.DictWriter(sys.stdout, fieldnames=result.keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerow(result)
