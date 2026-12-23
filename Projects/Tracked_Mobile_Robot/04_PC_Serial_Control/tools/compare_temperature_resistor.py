"""C-33 offline comparison of one resistor and one open input on RevA.3 board 1."""
import argparse
import csv
import math
from pathlib import Path
from statistics import mean, stdev

from export_adc_blocks import load_ntc_table, ntc_temperature
from export_temperature_adc import BLOCKS, read_temperature

PINS = {"J5": "pc2", "J6": "pc3"}
PULLUP_NOMINAL_OHM = 10_000
BASELINE = (Path(__file__).resolve().parents[2] / "assets/logs/pcb_design"
            / "2026-12-22_first_board/temperature_c32/temperature.csv")


def interval(rows):
    """Skip partial captures and the first two complete seconds, then take ten."""
    window = [r for r in rows if int(r["observed_blocks"]) == BLOCKS][2:12]
    if len(window) != 10:
        raise ValueError("need at least 12 complete TEMP_AVG windows")
    for a, b in zip(window, window[1:]):
        if ((int(b["seq"]) - int(a["seq"])) % 2**32 != BLOCKS or
                (int(b["board_ms"]) - int(a["board_ms"])) % 2**32 != 1000):
            raise ValueError("gap in comparison window")
    return window


def compare(source, connector, ohms):
    """Report both inputs. No calibration, channel reassignment or acceptance threshold."""
    if connector not in PINS or not math.isfinite(ohms) or ohms <= 0:
        raise ValueError("expected J5 or J6 and a positive resistance in ohms")
    window = interval(read_temperature(source))
    with BASELINE.open(encoding="utf-8", newline="") as data:
        reference = interval(csv.DictReader(data))
    table = load_ntc_table()
    ideal = 4096 * (ohms / (PULLUP_NOMINAL_OHM + ohms))
    if not 0 < ideal < 4096:
        raise ValueError("resistance outside the divider model")
    result = []
    for name, pin in PINS.items():
        active = name == connector
        key = pin + "_counts"
        samples = [float(row[key]) for row in window]
        avg = mean(samples)
        baseline = mean(float(row[key]) for row in reference)
        summary = dict(connector=name, pin=pin, setup="resistor" if active else "open",
                       first_seq=window[0]["seq"], last_seq=window[-1]["seq"],
                       n=len(samples), mean_counts=round(avg, 5), min_counts=min(samples),
                       max_counts=max(samples), sd_counts=round(stdev(samples), 5),
                       open_counts=round(baseline, 5), delta_counts=round(avg-baseline, 5))
        if active:
            # R3/R5 are nominal; 3.3 V excitation and VREF are assumed equal.
            equivalent = ntc_temperature(ideal, PULLUP_NOMINAL_OHM, table)
            temps = [ntc_temperature(x, PULLUP_NOMINAL_OHM, table) for x in samples]
            summary.update(resistor_ohm=ohms, nominal_counts=round(ideal, 5),
                           nominal_resistor_c=None if equivalent is None else round(equivalent, 5),
                           nominal_input_c=None if None in temps else round(mean(temps), 5))
        result.append(summary)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="one uninterrupted C-32-format USB boot")
    parser.add_argument("connector", choices=PINS, help="physical connector with the resistor")
    parser.add_argument("ohms", type=float, help="measured resistance in ohms, not kilohms")
    args = parser.parse_args()
    try:
        with args.capture.open("rb") as stream:
            results = compare(stream, args.connector, args.ohms)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    for row in results:
        print(" ".join(f"{key}={value}" for key, value in row.items()))


if __name__ == "__main__":
    main()
