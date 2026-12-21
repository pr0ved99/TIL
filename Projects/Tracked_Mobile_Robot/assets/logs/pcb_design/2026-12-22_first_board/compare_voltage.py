"""Reproduce RevA.3 board 1's C-3 single-point comparison. CSV goes to stdout."""
import csv
import json
from pathlib import Path
from statistics import mean, pstdev
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "04_PC_Serial_Control/tools"))
from export_adc_blocks import K1_SOURCE_GAIN, add_pin_voltages, read_capture

CAL_PATH = ROOT / "assets/logs/mvp_measurements/2026-11-24_e07_m01_pa4_vrefint/pa4_dmm_comparison.json"
# The user reported each UT210E display separately. Neither is the LTC3780 setting.
TRIALS = [
    ("J7", "B1", "adc_j7_12v_023754", "pa4", "k1_upstream_nominal_v", 11.62),
    ("J8", "H1", "adc_j8_12v_021348", "pb0", "k1_downstream_nominal_v", 11.62),
]


def compare(channel, point, capture, pin, output, meter_v, cal):
    rows = read_capture(HERE / (capture + ".log"))
    if not rows or any(r["message"] != "ADC_BLOCK" or r["valid"] != "1"
                       or int(r["seq"]) != i + 1
                       or int(r["board_ms"]) != int(rows[0]["board_ms"]) + 100 * i
                       for i, r in enumerate(rows)):
        raise ValueError(f"{capture}: check validity and sample continuity")
    active = [i for i, r in enumerate(rows) if float(r[pin + "_counts"]) >= 1900]
    if len(active) < 30 or active[-1] - active[0] + 1 != len(active):
        raise ValueError(f"{capture}: expected one continuous plateau")
    window = rows[active[0] + 10 : active[-1] - 9]
    add_pin_voltages(window, cal, k1_u2_on=True)
    if any(r["voltage_status"] != "ok" for r in window):
        raise ValueError(f"{capture}: reference missing")
    corrected = [float(r[output]) for r in window]
    counts = mean(float(r[pin + "_counts"]) for r in window)
    fixed = counts * 3.31 * float(K1_SOURCE_GAIN) / 4095
    # UT210E DC 20.00 V range. This is a meter specification, not a PCB tolerance.
    meter_spec = meter_v * 0.007 + 3 * 0.01
    return dict(channel=channel, point=point, source=capture + ".log",
                seq_start=window[0]["seq"], seq_end=window[-1]["seq"], n=len(window),
                meter_v=f"{meter_v:.2f}", meter_spec_mv=round(meter_spec * 1000, 2),
                vrefint_cal_counts=cal, vdda_v=round(mean(float(r["vdda_v"]) for r in window), 6),
                fixed_3v31_v=round(fixed, 6), fixed_minus_meter_mv=round((fixed-meter_v)*1000, 3),
                vref_based_v=round(mean(corrected), 6),
                vref_minus_meter_mv=round((mean(corrected)-meter_v)*1000, 3),
                vref_window_sd_mv=round(pstdev(corrected)*1000, 3),
                vref_within_meter_spec=abs(mean(corrected)-meter_v) <= meter_spec)


if __name__ == "__main__":
    calibration = json.loads(CAL_PATH.read_text(encoding="utf-8"))["vrefint_cal_counts"]
    results = [compare(*trial, calibration) for trial in TRIALS]
    writer = csv.DictWriter(sys.stdout, fieldnames=results[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
