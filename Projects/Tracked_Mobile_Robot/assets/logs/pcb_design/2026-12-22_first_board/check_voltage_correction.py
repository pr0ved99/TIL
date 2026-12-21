"""Compare one shared two-point correction against held-out UT210E readings.

Run from this directory with python3 -B check_voltage_correction.py.
Only writes a comparison to stdout. No instrument or firmware settings are changed.
"""
import csv
from decimal import Decimal
import json
from statistics import mean
import sys

import compare_common_voltage as common
import compare_voltage as single


def observations():
    cal = json.loads(common.CAL.read_text(encoding="utf-8"))["vrefint_cal_counts"]
    for trial in common.TRIALS:
        row = common.compare(*trial, cal)
        for channel, column in (("J7", "upstream_v"), ("J8", "downstream_v")):
            yield (row["trial"], channel, Decimal(row["meter_v"]), row[column],
                   row["n"], row["source"])
    for trial in single.TRIALS:
        row = single.compare(*trial, cal)
        yield ("C-3", row["channel"], Decimal(row["meter_v"]),
               Decimal(str(row["vref_based_v"])), row["n"], row["source"])


def anchor(data, trial):
    pairs = [(ch, meter, adc) for name, ch, meter, adc, _, _ in data if name == trial]
    if (sorted(ch for ch, _, _ in pairs) != ["J7", "J8"]
            or len({meter for _, meter, _ in pairs}) != 1):
        raise ValueError(f"{trial}: need both channels at one common input")
    return pairs[0][1], mean(adc for _, _, adc in pairs)


def grounded_channels():
    """Grounded bench inputs have no DMM readings. Keep them out of the fit."""
    source = "adc_zero_010032.log"
    rows = common.read_capture(common.HERE / source)
    cal = json.loads(common.CAL.read_text(encoding="utf-8"))["vrefint_cal_counts"]
    common.add_pin_voltages(rows, cal, k1_u2_on=True)
    if len(rows) != 104 or any(
            row["message"] != "ADC_BLOCK" or row["voltage_status"] != "ok"
            or int(row["seq"]) != 123 + i or int(row["board_ms"]) != 12803 + 100 * i
            for i, row in enumerate(rows)):
        raise ValueError("check C-2 ground capture")
    for channel, column in (("J7", common.UP), ("J8", common.DOWN)):
        yield dict(trial="C-2", channel=channel, use="ground_only", source=source,
                   blocks=len(rows), nominal_v=round(mean(Decimal(r[column]) for r in rows), 6))


def compare(data):
    lo, xlo = anchor(data, "C-5")
    hi, xhi = anchor(data, "C-7")
    if not (lo < hi and xlo < xhi):
        raise ValueError("expected increasing anchor values")
    slope = (hi - lo) / (xhi - xlo)
    intercept = lo - slope * xlo
    for trial, channel, meter, adc, n, source in sorted(data, key=lambda r: (r[2], r[1])):
        fit = trial in ("C-5", "C-7")
        if not fit and not (lo < meter < hi and xlo < adc < xhi):
            raise ValueError(f"{trial}: outside interpolation interval")
        predicted = adc * slope + intercept
        yield dict(trial=trial, channel=channel, use="fit" if fit else "check",
                   source=source, blocks=n, meter_v=meter, meter_spec_mv=meter * 7 + 30,
                   nominal_v=adc, nominal_minus_meter_mv=round((adc - meter) * 1000, 3),
                   shared_slope=round(slope, 10), shared_offset_v=round(intercept, 10),
                   candidate_v=round(predicted, 6),
                   candidate_minus_meter_mv=round((predicted - meter) * 1000, 3))


if __name__ == "__main__":
    results = list(compare(list(observations())))
    writer = csv.DictWriter(sys.stdout, fieldnames=results[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
    writer.writerows(grounded_channels())
