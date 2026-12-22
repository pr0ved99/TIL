"""Convert a saved STM32 ADC_BLOCK / TEMP_AVG capture to a wide CSV."""

import argparse
import csv
import math
import re
from decimal import Decimal
from pathlib import Path


PIN_CHANNELS = ("pa4", "pb0", "pc0", "pc1", "pc2", "pc3")
CHANNELS = (*PIN_CHANNELS, "vrefint")
MESSAGE_CHANNELS = {"ADC_BLOCK": CHANNELS, "TEMP_AVG": ("pc2", "pc3")}
COLUMNS = ("source_line", "message", "seq", "board_ms", "pc_s_since_arm", "valid",
           "reason", *(channel + "_counts" for channel in CHANNELS))
VOLTAGE_COLUMNS = ("vrefint_cal_counts", "voltage_status", "vdda_v",
                   *(channel + "_pin_v" for channel in PIN_CHANNELS))
K1_COLUMNS_BY_PIN = {"pa4": "k1_upstream_nominal_v", "pb0": "k1_downstream_nominal_v"}
# RevA.3, including the 2.2 kΩ chassis resistor on each branch, with U2 conducting.
K1_SOURCE_GAIN = Decimal("7.27208")
CURRENT_SENSITIVITY_V_PER_A = 0.044
NTC_TABLE = (Path(__file__).resolve().parents[2] / "assets/logs/sensor_design"
             / "2026-10-22_ntc_input_design/nominal_rt_divider.csv")


def parse_frame(line):
    message, *items = line.split(",")
    fields = {}
    for item in items:
        key, separator, value = item.partition("=")
        if not separator or not value or key in fields:
            raise ValueError("empty or duplicate frame field")
        fields[key] = value

    if message == "ADC_BLOCK" and fields.keys() == {"valid", "reason"} and fields["valid"] == "0":
        return {"message": message, **fields}
    if message not in MESSAGE_CHANNELS:
        raise ValueError("unknown message")
    channels = MESSAGE_CHANNELS[message]
    expected = {"seq", "ms", "valid"} | {channel + "_x100" for channel in channels}
    if fields.keys() != expected or fields["valid"] != "1":
        raise ValueError("unexpected frame fields or validity")
    if not all(re.fullmatch(r"[0-9]+", value) for value in fields.values()):
        raise ValueError("expected unsigned integers")

    row = {"message": message, "seq": fields["seq"], "board_ms": fields["ms"], "valid": "1"}
    for channel in channels:
        count_x100 = int(fields[channel + "_x100"])
        if count_x100 > 4095 * 100:
            raise ValueError(f"{channel} exceeds the 12-bit ADC range")
        row[channel + "_counts"] = str(Decimal(count_x100).scaleb(-2))
    return row


def read_capture(path):
    rows = []
    with path.open("rb") as source:
        for number, line in enumerate(source, 1):
            try:
                row = parse_frame(line.rstrip(b"\r\n").decode("ascii"))
            except ValueError as error:
                raise ValueError(f"{path.name} line {number}: {error}") from error
            rows.append({"source_line": number, **row})
    if not rows:
        raise ValueError("empty UART capture")
    return rows


def add_receipt_times(rows, path):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source, delimiter="\t")
        if next(reader, []) != ["line", "pc_s_since_arm"]:
            raise ValueError("expected a line-indexed receipt TSV (line, pc_s_since_arm)")
        times = [entry for entry in reader if entry[:1] != ["# capture_end_pc_s_since_arm"]]
    if len(times) != len(rows):
        raise ValueError("UART and receipt TSV line counts differ")
    for row, entry in zip(rows, times):
        if (len(entry) != 2 or entry[0] != str(row["source_line"])
                or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", entry[1])):
            raise ValueError(f"invalid receipt entry for UART line {row['source_line']}")
        row["pc_s_since_arm"] = entry[1]


def add_pin_voltages(rows, calibration, *, k1_u2_on=False, pins=PIN_CHANNELS):
    # STM32F446 factory calibration uses VDDA = 3.30 V and a 12-bit ADC.
    reference_product = Decimal("3.30") * calibration
    for row in rows:
        row["vrefint_cal_counts"] = calibration
        if row["valid"] == "0":
            row["voltage_status"] = "invalid_block"
            continue
        if row["message"] == "TEMP_AVG":
            row["voltage_status"] = "no_window_vrefint"
            continue
        reference_counts = Decimal(row["vrefint_counts"])
        if reference_counts == 0:
            row["voltage_status"] = "zero_vrefint"
            continue
        vdda = reference_product / reference_counts
        row["voltage_status"] = "ok"
        row["vdda_v"] = f"{vdda:.6f}"
        for channel in pins:
            pin_voltage = vdda * Decimal(row[channel + "_counts"]) / 4095
            row[channel + "_pin_v"] = f"{pin_voltage:.6f}"
            if k1_u2_on and channel in K1_COLUMNS_BY_PIN:
                row[K1_COLUMNS_BY_PIN[channel]] = f"{pin_voltage * K1_SOURCE_GAIN:.6f}"


def load_ntc_table():
    with NTC_TABLE.open(encoding="utf-8", newline="") as source:
        return [(float(r["temperature_C"]), float(r["ntc_ohm"])) for r in csv.DictReader(source)
                if 0 <= float(r["temperature_C"]) <= 100]


def ntc_temperature(counts, fixed_ohm, table):
    # Bench divider shares the ADC reference rail (assumed ratio VEXC/VREF = 1).
    # TEMP_AVG is a 12-bit mean code, using the 4096-bin convention of the bench.
    q = float(counts) / 4096
    resistance = fixed_ohm * q / (1 - q)
    for (t0, r0), (t1, r1) in zip(table, table[1:]):
        if r1 <= resistance <= r0:
            return t0 + (t1 - t0) * math.log(resistance / r0) / math.log(r1 / r0)
    return None


def add_bench_units(rows, zero_volts, fixed_ohms):
    table = load_ntc_table() if fixed_ohms else []
    for row in rows:
        if row["valid"] == "0":
            continue
        if row["message"] in ("ADC_BLOCK", "CURRENT_ADC") and row.get("voltage_status") == "ok":
            for pin, zero in zero_volts.items():
                v = float(row[f"{pin}_pin_v"])
                row[f"{pin}_bench_a"] = f"{(v - zero) / CURRENT_SENSITIVITY_V_PER_A:.6f}"
        if row["message"] == "TEMP_AVG":
            for pin, fixed in fixed_ohms.items():
                temp = ntc_temperature(row[f"{pin}_counts"], fixed, table)
                row[f"{pin}_ntc_status"] = "outside_rt_table" if temp is None else "ok"
                if temp is not None:
                    row[f"{pin}_bench_c"] = f"{temp:.5f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="UART log with complete frames")
    parser.add_argument("output", type=Path, help="new CSV file")
    parser.add_argument("--rx", type=Path, help="matching line-indexed PC receipt TSV")
    parser.add_argument("--vrefint-cal", type=int, metavar="COUNTS",
                        help="append pin voltages using this STM32F446 chip's factory calibration")
    parser.add_argument("--reva3-k1-u2-on", action="store_true",
                        help="append nominal K1 branch voltages assuming RevA.3 with U2 on "
                             "throughout the capture (requires --vrefint-cal)")
    for pin in ("pc0", "pc1"):
        parser.add_argument(f"--{pin}-zero-v", type=float, metavar="V",
                            help=f"append {pin} bench current using its measured zero-load pin voltage "
                                 "and nominal 0.044 V/A (requires --vrefint-cal)")
    for pin in ("pc2", "pc3"):
        parser.add_argument(f"--{pin}-fixed-ohm", type=float, metavar="OHMS",
                            help=f"append {pin} TEMP_AVG nominal °C for this measured pull-up, "
                                 "assuming VEXC/VREF=1 (0–100 °C table)")
    args = parser.parse_args()
    zero_volts = {pin: value for pin, value in (("pc0", args.pc0_zero_v), ("pc1", args.pc1_zero_v))
                  if value is not None}
    fixed_ohms = {pin: value for pin, value in (("pc2", args.pc2_fixed_ohm), ("pc3", args.pc3_fixed_ohm))
                  if value is not None}
    if zero_volts and args.vrefint_cal is None:
        parser.error("current conversion requires --vrefint-cal")
    if any(not math.isfinite(v) or v <= 0 for v in (*zero_volts.values(), *fixed_ohms.values())):
        parser.error("bench zero voltages and pull-up resistances must be positive finite values")
    if args.reva3_k1_u2_on and args.vrefint_cal is None:
        parser.error("--reva3-k1-u2-on requires --vrefint-cal")
    columns = COLUMNS
    try:
        rows = read_capture(args.capture)
        if args.rx:
            add_receipt_times(rows, args.rx)
        if args.vrefint_cal is not None:
            if not 1 <= args.vrefint_cal <= 4095:
                raise ValueError("VREFINT_CAL must be between 1 and 4095 counts")
            add_pin_voltages(rows, args.vrefint_cal, k1_u2_on=args.reva3_k1_u2_on)
            columns += VOLTAGE_COLUMNS
            if args.reva3_k1_u2_on:
                columns += tuple(K1_COLUMNS_BY_PIN.values())
        if zero_volts or fixed_ohms:
            add_bench_units(rows, zero_volts, fixed_ohms)
            columns += tuple(f"{pin}_bench_a" for pin in zero_volts)
            for pin in fixed_ohms:
                columns += (f"{pin}_bench_c", f"{pin}_ntc_status")
        with args.output.open("x", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
