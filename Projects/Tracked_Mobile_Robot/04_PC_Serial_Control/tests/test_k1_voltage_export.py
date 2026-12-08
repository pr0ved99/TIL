import csv
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / "04_PC_Serial_Control/tools/export_adc_blocks.py"
CAPTURE = ROOT / "assets/logs/mvp_measurements/2026-12-08_e07_k1_synthetic/k1_synthetic.log"
UP = "k1_upstream_nominal_v"
DOWN = "k1_downstream_nominal_v"


def test_k1_csv_channel_order_and_invalid_rows(tmp_path):
    capture = tmp_path / "inputs.log"
    # Add two isolated conversion edge cases to the saved three-block/timeout case.
    frames = CAPTURE.read_text().splitlines()
    frames.extend([
        frames[0].replace("vrefint_x100=150800", "vrefint_x100=0"),
        "TEMP_AVG,seq=10,ms=1000,pc2_x100=200000,pc3_x100=200000,valid=1",
    ])
    capture.write_text("\n".join(frames) + "\n")
    output = tmp_path / "export.csv"
    subprocess.run([sys.executable, EXPORT, capture, output, "--vrefint-cal", "1508",
                    "--reva3-k1-u2-on"], check=True)
    with output.open(newline="") as data:
        rows = list(csv.DictReader(data))
    assert len(rows) == 6
    # Inputs encode independent source voltages via the forward resistor network.
    for row, expected in zip(rows[:3], [(12, 0), (12, 6), (6, 12)]):
        assert row["valid"] == "1" and row["voltage_status"] == "ok"
        assert (float(row[UP]), float(row[DOWN])) == pytest.approx(expected, abs=0.00004, rel=0)
    assert rows[0][DOWN] == "0.000000"
    assert rows[3]["valid"] == "0" and rows[3]["reason"] == "block_timeout"
    assert [r["voltage_status"] for r in rows[3:]] == [
        "invalid_block", "zero_vrefint", "no_window_vrefint",
    ]
    assert all(r[UP] == r[DOWN] == "" for r in rows[3:])


def test_k1_export_requires_explicit_mode_and_calibration(tmp_path):
    output = tmp_path / "export.csv"
    args = [sys.executable, EXPORT, CAPTURE, output]
    result = subprocess.run([*args, "--reva3-k1-u2-on"], capture_output=True, text=True)
    assert result.returncode != 0 and "requires --vrefint-cal" in result.stderr
    assert not output.exists()
    subprocess.run([*args, "--vrefint-cal", "1508"], check=True)
    with output.open(newline="") as data:
        columns = csv.DictReader(data).fieldnames
    assert UP not in columns and DOWN not in columns
