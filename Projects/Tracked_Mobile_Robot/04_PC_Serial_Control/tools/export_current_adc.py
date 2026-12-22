"""Read one continuous C-29 interval from a mixed ST-LINK USB capture. Offline only."""
import argparse
import csv
from decimal import Decimal
import math
from pathlib import Path
import re

from export_adc_blocks import add_bench_units, add_pin_voltages
from k1_voltage import PERIOD_MS, UINT32_MAX


PINS = ("pc0", "pc1")
COLUMNS = ("source_line", "message", "seq", "board_ms", "valid", "pc0_counts",
           "pc1_counts", "vrefint_counts", "vrefint_cal_counts", "voltage_status",
           "vdda_v", "pc0_pin_v", "pc1_pin_v")
FRAME = re.compile(
    rb"CURRENT_ADC,seq=(\d{1,10}),ms=(\d{1,10}),pc0_x100=(\d{1,6}),"
    rb"pc1_x100=(\d{1,6}),vrefint_x100=(\d{1,6}),cal=(\d{1,4}),valid=1\r\n")
FAULT = re.compile(rb"CURRENT_ADC,seq=\d+,ms=\d+,valid=0,reason=([a-z0-9_]+)\r\n")


def read_current(source):
    """Allow a late start. Never average across missing samples, errors or a reset."""
    rows = []
    for number, raw in enumerate(source, 1):
        if b"CURRENT_ADC" not in raw:
            continue  # Other diagnostics share the USB serial port.
        fault = FAULT.fullmatch(raw)
        if fault:
            raise ValueError(f"line {number}: ADC fault {fault[1].decode('ascii')}")
        frame = FRAME.fullmatch(raw)
        if not frame:
            raise ValueError(f"line {number}: malformed CURRENT_ADC")
        seq, ms, left, right, ref, cal = map(int, frame.groups())
        if seq > UINT32_MAX or ms > UINT32_MAX:
            raise ValueError(f"line {number}: counter outside uint32")
        if max(left, right, ref) > 409500 or not ref or not 1 <= cal <= 4095:
            raise ValueError(f"line {number}: ADC or calibration out of range")
        if rows:
            prev = rows[-1]
            if ((seq - prev["seq"]) & UINT32_MAX) != 1 or (
                    (ms - prev["board_ms"]) & UINT32_MAX) != PERIOD_MS:
                raise ValueError(f"line {number}: discontinuity at seq={seq}, ms={ms}")
            if cal != prev["vrefint_cal_counts"]:
                raise ValueError(f"line {number}: calibration changed")
        row = {"source_line": number, "message": "CURRENT_ADC", "seq": seq,
               "board_ms": ms, "valid": "1"}
        for channel, value in zip((*PINS, "vrefint"), (left, right, ref)):
            row[channel + "_counts"] = str(Decimal(value).scaleb(-2))
        add_pin_voltages([row], cal, pins=PINS)
        if not Decimal("3.2") <= Decimal(row["vdda_v"]) <= Decimal("3.4"):
            raise ValueError(f"line {number}: VDDA outside the K1 reference range")
        rows.append(row)
    if not rows:
        raise ValueError("no CURRENT_ADC records")
    return rows


def export(capture, output, zero_volts):
    with capture.open("rb") as source:
        rows = read_current(source)
    # Never substitute nominal mid-supply or a previous board's zero point.
    for pin, zero in zero_volts.items():
        if pin not in PINS or not math.isfinite(zero) or not 0 < zero < min(
                float(r["vdda_v"]) for r in rows):
            raise ValueError(f"invalid measured zero for {pin}")
        for row in rows:
            if Decimal(row[pin + "_counts"]) in (0, 4095):
                raise ValueError(f"line {row['source_line']}: {pin} at ADC rail")
            row[pin + "_zero_v"] = zero
    add_bench_units(rows, zero_volts, {})
    columns = COLUMNS + tuple(pin + suffix for pin in zero_volts
                              for suffix in ("_zero_v", "_bench_a"))
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="raw mixed binary file with CRLF records")
    parser.add_argument("output", type=Path, help="new CSV file")
    for pin in PINS:
        parser.add_argument(f"--{pin}-zero-v", type=float, metavar="V",
                            help=f"optional measured {pin} zero for a nominal bench A estimate")
    args = parser.parse_args()
    zeros = {pin: vars(args)[pin + "_zero_v"] for pin in PINS
             if vars(args)[pin + "_zero_v"] is not None}
    try:
        rows = export(args.capture, args.output, zeros)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"{len(rows)} blocks, seq={rows[0]['seq']}..{rows[-1]['seq']}")
    for pin in PINS:
        volts = [float(r[pin + "_pin_v"]) for r in rows]
        print(f"{pin} mean={sum(volts)/len(volts):.6f} V  min={min(volts):.6f} V  "
              f"max={max(volts):.6f} V")


if __name__ == "__main__":
    main()
