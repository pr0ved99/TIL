"""Recalculate and check board 1 common-input measurements. Write a CSV to stdout."""
import csv
from decimal import Decimal
import json
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "04_PC_Serial_Control/tools"))
from export_adc_blocks import read_capture, add_pin_voltages

CAL = ROOT / "assets/logs/mvp_measurements/2026-11-24_e07_m01_pa4_vrefint/pa4_dmm_comparison.json"
# Trial, capture stem, UT210E at B1 (V), minimum counts on both channels.
TRIALS = (
    ("C-5", "adc_common_4v_033941", "3.99", 625),
    ("C-4", "adc_common_8v_031938", "7.98", 1250),
    ("C-6", "adc_common_12v6_035514", "12.58", 1970),
    ("C-7", "adc_common_upper_041435", "15.84", 2500),
)
UP, DOWN = "k1_upstream_nominal_v", "k1_downstream_nominal_v"
CHECK_FIELDS = ("seq", "board_ms", "valid", "pa4_counts", "pb0_counts",
                "vrefint_counts", "vdda_v", UP, DOWN)


def compare(trial, stem, display, threshold, cal):
    rows = read_capture(HERE / (stem + ".log"))
    if not rows or any(r["message"] != "ADC_BLOCK" or r["valid"] != "1"
                       or int(r["seq"]) != i + 1
                       or int(r["board_ms"]) != int(rows[0]["board_ms"]) + 100 * i
                       for i, r in enumerate(rows)):
        raise ValueError(f"{trial}: check ADC validity and sample continuity")
    active = [i for i, r in enumerate(rows)
              if min(Decimal(r["pa4_counts"]), Decimal(r["pb0_counts"])) >= threshold]
    if len(active) < 30 or active[-1] - active[0] + 1 != len(active):
        raise ValueError(f"{trial}: expected one continuous interval of at least 30 blocks")
    first, last = active[10], active[-11]
    add_pin_voltages(rows, cal, k1_u2_on=True)
    with (HERE / (stem + ".csv")).open(encoding="utf-8", newline="") as stream:
        for i, (raw, saved) in enumerate(zip(rows, csv.DictReader(stream), strict=True)):
            if (raw["voltage_status"] != "ok"
                    or any(raw[key] != saved[key] for key in CHECK_FIELDS)
                    or (Decimal(raw[UP]) - Decimal(raw[DOWN])) * 1000 != Decimal(saved["up_minus_down_mv"])
                    or int(saved["comparison_window"]) != int(first <= i <= last)):
                raise ValueError(f"{trial}: check CSV against ADC block {i+1}")
    window = rows[first:last + 1]
    front = [Decimal(r[UP]) for r in window]
    rear = [Decimal(r[DOWN]) for r in window]
    delta = [(a - b) * 1000 for a, b in zip(front, rear)]
    meter = Decimal(display)
    return dict(trial=trial, source=stem + ".log", threshold_counts=threshold,
                first_seq=window[0]["seq"], last_seq=window[-1]["seq"], n=len(window),
                meter_v=display, meter_spec_mv=meter * 7 + 30,
                upstream_v=round(mean(front), 6), downstream_v=round(mean(rear), 6),
                up_minus_meter_mv=round((mean(front) - meter) * 1000, 3),
                down_minus_meter_mv=round((mean(rear) - meter) * 1000, 3),
                up_minus_down_avg_mv=round(mean(delta), 3),
                up_minus_down_min_mv=round(min(delta), 3), up_minus_down_max_mv=round(max(delta), 3))


if __name__ == "__main__":
    calibration = json.loads(CAL.read_text(encoding="utf-8"))["vrefint_cal_counts"]
    results = [compare(*trial, calibration) for trial in TRIALS]
    writer = csv.DictWriter(sys.stdout, fieldnames=results[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
