"""Synthetic counts only. The C-32 open-input reference is the published measurement."""
from io import BytesIO
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from compare_temperature_resistor import compare


def capture(j5, j6, n=120):
    lines = []
    for i in range(1, n+1):
        lines.append(f"CURRENT_ADC,seq={i},ms={100*i},pc0_x100=205000,pc1_x100=204700,"
                     "vrefint_x100=150200,cal=1508,valid=1\r\n")
        if i % 10 == 0:
            left, right = (0, 0) if i < 30 else (j5, j6)
            lines.append(f"TEMP_AVG,seq={i},ms={100*i},pc2_x100={left},pc3_x100={right},valid=1\r\n")
    return "".join(lines).encode()


@pytest.mark.parametrize("name,i", [("J5", 0), ("J6", 1)])
def test_swap_and_warmup(name, i):
    pair = [409200, 409300]
    pair[i] = 204800
    rows = compare(BytesIO(capture(*pair)), name, 10000)
    selected, other = rows[i], rows[1-i]
    assert (selected["first_seq"], selected["last_seq"], selected["n"]) == (30, 120, 10)
    assert selected["mean_counts"] == selected["nominal_counts"] == 2048
    assert selected["nominal_input_c"] == selected["nominal_resistor_c"] == 25
    assert selected["delta_counts"] < -2000 and abs(other["delta_counts"]) < 1
    assert "nominal_input_c" not in other


def test_unexpected_response_is_not_relabelled():
    left, right = compare(BytesIO(capture(409300, 204800)), "J5", 10000)
    assert left["setup"] == "resistor" and left["nominal_input_c"] is None
    assert right["setup"] == "open" and right["delta_counts"] < -2000


def test_uses_measured_ohms():
    left, _ = compare(BytesIO(capture(205819, 409300)), "J5", 10100)
    assert left["nominal_counts"] == pytest.approx(2058.189, abs=0.001)
    assert left["nominal_resistor_c"] == pytest.approx(24.74, abs=0.001)


@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf")])
def test_invalid_resistance(value):
    with pytest.raises(ValueError):
        compare(BytesIO(capture(204800, 409300)), "J5", value)


def test_incomplete_or_missing_samples():
    raw = capture(204800, 409300)
    for broken in (capture(204800, 409300, 119), raw+raw,
                   raw.replace(b"TEMP_AVG,seq=70,", b"MISSING,seq=70,"),
                   raw.replace(b"CURRENT_ADC,seq=51,", b"MISSING,seq=51,")):
        with pytest.raises(ValueError):
            compare(BytesIO(broken), "J5", 10000)
