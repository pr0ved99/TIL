"""Compare a whole, unpowered-chassis capture against RevA.3 board 1 history.

No serial access. Input is an ADC_BLOCK-only log. No voltage correction at zero.
The historical range is a screening reference, not a power or fuse safety limit.
"""
import argparse
import csv
from decimal import Decimal
from itertools import accumulate
import json
from pathlib import Path
import sys

from summarize_k1_window import summarize
from compare_common_voltage import CAL, DOWN, HERE, UP
from export_adc_blocks import add_pin_voltages, read_capture


# Whole C-10, then only the pre-rise parts of C-11 and C-12.
HISTORY = (
    ("adc_k1_off_075320.log", 295),
    ("adc_k1_open_080021.log", 935),
    ("adc_k1_contact_081559.log", 2890),
)
WINDOW = 100  # 100 ms per ADC block


def reference():
    records = [summarize(HERE / name, 1, last) for name, last in HISTORY]
    return {
        channel: (min(r[channel + "_min_v"] for r in records),
                  max(r[channel + "_max_v"] for r in records))
        for channel in ("j7", "j8")
    }


def compare(path):
    rows = read_capture(path)
    if len(rows) < WINDOW:
        raise ValueError(f"need at least {WINDOW} complete ADC blocks")
    for i, row in enumerate(rows):
        if row["message"] != "ADC_BLOCK" or row["valid"] != "1":
            raise ValueError(f"invalid ADC block at line {i + 1}")
        if (int(row["seq"]) != int(rows[0]["seq"]) + i
                or int(row["board_ms"]) != int(rows[0]["board_ms"]) + 100 * i):
            raise ValueError(f"gap or restart at line {i + 1}")
    cal = json.loads(CAL.read_text(encoding="utf-8"))["vrefint_cal_counts"]
    add_pin_voltages(rows, cal, k1_u2_on=True)
    if any(r["voltage_status"] != "ok" for r in rows):
        raise ValueError("missing reference voltage")

    bounds = reference()
    results = []
    for channel, key in (("j7", UP), ("j8", DOWN)):
        low, high = bounds[channel]
        values = [Decimal(r[key]) for r in rows]
        sums = list(accumulate(values, initial=Decimal(0)))
        averages = [(end - start) / WINDOW for start, end in zip(sums, sums[WINDOW:])]
        outside = [i for i, value in enumerate(values) if not low <= value <= high]
        if min(averages) < low or max(averages) > high:
            status = "review_mean"
        elif outside:
            status = "review_block"
        else:
            status = "within_history"
        results.append(dict(
            source=path.name, channel=channel, blocks=len(rows), status=status,
            ref_min_mv=low * 1000, ref_max_mv=high * 1000,
            min_mv=min(values) * 1000, mean_mv=round(sums[-1] * 1000 / len(rows), 3),
            max_mv=max(values) * 1000, outside_blocks=len(outside),
            first_outside_seq=rows[outside[0]]["seq"] if outside else "",
            window_min_mv=min(averages) * 1000, window_max_mv=max(averages) * 1000,
        ))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="one complete ADC_BLOCK-only log")
    args = parser.parse_args()
    try:
        result = compare(args.log)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    output = csv.DictWriter(sys.stdout, fieldnames=result[0].keys(), lineterminator="\n")
    output.writeheader()
    output.writerows(result)
    sys.exit(int(any(r["status"] != "within_history" for r in result)))
