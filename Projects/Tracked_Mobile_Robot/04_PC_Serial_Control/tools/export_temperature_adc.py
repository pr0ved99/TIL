"""Check J5/J6 one-second windows against C-29 current frames in a C-32 USB capture."""
import argparse
import csv
from decimal import Decimal
import math
from pathlib import Path
import re

from export_adc_blocks import add_bench_units
from export_current_adc import read_current


PINS = ("pc2", "pc3")
BLOCKS = 10
FRAME = re.compile(rb"TEMP_AVG,seq=(\d{1,10}),ms=(\d{1,10}),"
                   rb"pc2_x100=(\d{1,6}),pc3_x100=(\d{1,6}),valid=1\r\n")


def read_temperature(source):
    """Validate all frames. Mark a leading window if recording began mid-window."""
    frames = {}

    def capture():
        for number, raw in enumerate(source, 1):
            if b"TEMP_AVG" in raw:
                match = FRAME.fullmatch(raw)
                if not match:
                    raise ValueError(f"line {number}: malformed or invalid TEMP_AVG")
                frames[number] = tuple(map(int, match.groups()))
            yield raw

    # Reuse C-29 checks for faults, uint32 wrap, lost blocks, timing and VREFINT.
    current = read_current(capture())
    rows = []
    count = 0
    for block in current:
        count += 1
        number = block["source_line"] + 1
        frame = frames.pop(number, None)
        if frame is None:
            if count >= BLOCKS:
                raise ValueError(f"after line {number - 1}: missing TEMP_AVG")
            continue
        seq, ms, pc2, pc3 = frame
        if (seq, ms) != (block["seq"], block["board_ms"]):
            raise ValueError(f"line {number}: TEMP_AVG and CURRENT_ADC disagree")
        if rows and count != BLOCKS:
            raise ValueError(f"line {number}: unexpected TEMP_AVG after {count} blocks")
        if max(pc2, pc3) > 409500:
            raise ValueError(f"line {number}: temperature ADC outside 12-bit range")
        row = {"source_line": number, "message": "TEMP_AVG", "seq": seq,
               "board_ms": ms, "valid": "1", "observed_blocks": count}
        for pin, value in zip(PINS, (pc2, pc3)):
            row[pin + "_counts"] = str(Decimal(value).scaleb(-2))
            row[pin + "_ntc_status"] = "adc_rail" if value in (0, 409500) else "raw_only"
        rows.append(row)
        count = 0
    if frames:
        raise ValueError(f"line {min(frames)}: TEMP_AVG without adjacent CURRENT_ADC")
    if not rows or rows[-1]["observed_blocks"] < BLOCKS:
        raise ValueError("no TEMP_AVG with ten observed CURRENT_ADC blocks")
    return rows


def export(capture, output, fixed_ohms):
    for pin, ohms in fixed_ohms.items():
        if pin not in PINS or not math.isfinite(ohms) or ohms <= 0:
            raise ValueError(f"invalid measured pull-up resistance for {pin}")
    with capture.open("rb") as source:
        rows = read_temperature(source)
    # A late start leaves the first window unverified. Keep its raw data only.
    for pin, ohms in fixed_ohms.items():
        usable = [r for r in rows if r["observed_blocks"] == BLOCKS
                  and r[pin + "_ntc_status"] != "adc_rail"]
        add_bench_units(usable, {}, {pin: ohms})
    columns = [
        "source_line", "message", "seq", "board_ms", "valid", "observed_blocks",
        "pc2_counts", "pc2_ntc_status", "pc3_counts", "pc3_ntc_status",
        *(pin + "_bench_c" for pin in PINS if pin in fixed_ohms)]
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="mixed binary capture with CRLF records")
    parser.add_argument("output", type=Path, help="new CSV file")
    for pin in PINS:
        parser.add_argument(f"--{pin}-fixed-ohm", type=float, metavar="OHM",
                            help=f"measured {pin} pull-up for optional nominal bench degrees C")
    args = parser.parse_args()
    fixed = {pin: vars(args)[pin + "_fixed_ohm"] for pin in PINS
             if vars(args)[pin + "_fixed_ohm"] is not None}
    try:
        rows = export(args.capture, args.output, fixed)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    complete = sum(r["observed_blocks"] == BLOCKS for r in rows)
    print(f"{complete} complete windows, {len(rows)-complete} partial, "
          f"seq={rows[0]['seq']}..{rows[-1]['seq']}")
    for pin, connector in zip(PINS, ("J5", "J6")):
        values = [Decimal(r[pin + "_counts"]) for r in rows if r["observed_blocks"] == BLOCKS]
        print(f"{connector} {pin} counts={min(values)}..{max(values)}")


if __name__ == "__main__":
    main()
