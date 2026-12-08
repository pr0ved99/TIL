import csv
from pathlib import Path
import subprocess
import sys

import pytest


PROJECT = Path(__file__).resolve().parents[2]
EXPORT = PROJECT / "04_PC_Serial_Control/tools/export_adc_blocks.py"
MEASUREMENTS = PROJECT / "assets/logs/mvp_measurements"


def export(tmp_path, capture, *options):
    output = tmp_path / "bench.csv"
    subprocess.run([sys.executable, EXPORT, capture, output, *options], check=True)
    with output.open(newline="") as stream:
        return list(csv.DictReader(stream))


@pytest.mark.parametrize("pin,resistor", [
    (pin, resistor) for pin in ("pc2", "pc3") for resistor in ("10k10", "4k15_4k16", "1k661")
])
def test_resistor_substitution_matches_archived_calculation(tmp_path, pin, resistor):
    folder = MEASUREMENTS / "2026-12-08_e07_ntc"
    capture, = folder.glob(f"substitution_{pin}_{resistor}_*.log")
    comparison, = folder.glob(capture.stem + "_*_comparison.csv")
    with comparison.open(newline="") as stream:
        check = next(csv.DictReader(stream))
    rows = export(tmp_path, capture, f"--{pin}-fixed-ohm", check["fixed_ohm_dmm"])
    sample, = (r for r in rows if r["message"] == "TEMP_AVG" and r["seq"] == check["temp_avg_seq"])
    assert float(sample[f"{pin}_bench_c"]) == pytest.approx(float(check["pc_offline_equivalent_c"]), abs=0.00002, rel=0)
    assert sample[f"{pin}_ntc_status"] == "ok"
    assert all(r[f"{pin}_bench_c"] == "" for r in rows if r["message"] == "ADC_BLOCK")


def test_invalid_frames_and_channel_selection(tmp_path):
    stem = MEASUREMENTS / "2026-12-08_e07_m02_temp_avg/temp_avg_stop_frozen_174220_601408"
    frames = stem.with_suffix(".log").read_text().splitlines()
    sample = frames[0].replace("vrefint_x100=149997", "vrefint_x100=0")
    frames += [sample, "TEMP_AVG,seq=10,ms=1000,pc2_x100=0,pc3_x100=204800,valid=1"]
    path = tmp_path / "inputs.log"
    path.write_text("\n".join(frames) + "\n")
    rows = export(tmp_path, path, "--vrefint-cal", "1508", "--pc0-zero-v", "1.65",
                  "--pc2-fixed-ohm", "10000", "--pc3-fixed-ohm", "10000")
    assert "pc1_bench_a" not in rows[0]
    timeout, zero_reference, temperature = rows[-3:]
    assert timeout["valid"] == "0" and timeout["reason"] == "block_timeout"
    assert timeout["board_ms"] == timeout["pc0_bench_a"] == timeout["pc2_bench_c"] == ""
    assert zero_reference["voltage_status"] == "zero_vrefint" and zero_reference["pc0_bench_a"] == ""
    assert temperature["pc0_bench_a"] == temperature["pc2_bench_c"] == ""
    assert temperature["pc2_ntc_status"] == "outside_rt_table"
    assert float(temperature["pc3_bench_c"]) == 25.0


@pytest.mark.parametrize("name,pin,zero,first,last,expected", [
    ("sensor1_pc0_load_step_200904_324321", "pc0", "1.659767", 3966, 4066, 0.93446),
    ("sensor2_pc1_reverse_load_step_202628_161022", "pc1", "1.658116", 3598, 3698, -0.94140),
])
def test_signed_current_from_timed_capture(tmp_path, name, pin, zero, first, last, expected):
    stem = MEASUREMENTS / "2026-12-08_e07_current_dc" / name
    rows = export(tmp_path, stem.with_suffix(".log"), "--rx", stem.with_suffix(".tsv"),
                  "--vrefint-cal", "1508", f"--{pin}-zero-v", zero)
    load = [r for r in rows if r["message"] == "ADC_BLOCK" and first <= int(r["seq"]) <= last]
    assert len(load) == last - first + 1
    assert float(load[-1]["pc_s_since_arm"]) > float(load[0]["pc_s_since_arm"])
    assert int(load[-1]["board_ms"]) > int(load[0]["board_ms"])
    assert sum(float(r[f"{pin}_bench_a"]) for r in load) / len(load) == pytest.approx(expected, abs=1e-5)
