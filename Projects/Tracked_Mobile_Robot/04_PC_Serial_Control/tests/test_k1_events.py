"""C-20 mixed UART audit. No hardware or simulated MCU clock access required."""
from io import BytesIO
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from check_k1_events import check_capture


def adc(seq):
    return (f"ADC_BLOCK,seq={seq},ms={100 * seq},pa4_x100=215000,vrefint_x100=150800,"
            "pb0_x100=200,pc0_x100=0,pc1_x100=0,pc2_x100=0,pc3_x100=0,valid=1\r\n").encode()


def event(seq, state):
    return (f"K1_STATE,seq={seq},ms={100 * seq},state={state},"
            "j7_uv=12599611,j8_uv=11721\r\n").encode()


FIRST = event(1, "PENDING,reason=J7_ONLY")
SECOND = event(2, "J7_ONLY,reason=-")
STABLE = adc(1) + FIRST + adc(2) + SECOND + adc(3)


def test_mixed_stream_and_restart():
    raw = (b"ENC,seq=1,t_ms=101,tim3=0,tim5=0\r\n" + adc(1)
           + b"IMU_BOOT,i=0,n=1,drop=0,ms=500,event=first_int_timeout,hex=\r\n"
           + FIRST + adc(2) + SECOND + adc(3) + STABLE)
    rows = check_capture(BytesIO(raw), 1508)
    assert [r[:4] for r in rows] == [(1, 4, 1, 100), (1, 6, 2, 200),
                                     (2, 9, 1, 100), (2, 11, 2, 200)]


@pytest.mark.parametrize(("raw", "error"), [
    (adc(1) + adc(2), "missing K1_STATE"),
    (adc(1) + FIRST + adc(2), "end of capture missing"),
    (adc(1) + FIRST[:-3], "truncated"),
    (adc(1) + FIRST + FIRST, "unexpected K1_STATE"),
    (STABLE + event(3, "J7_ONLY,reason=-"), "unexpected K1_STATE"),
    (adc(1) + FIRST.replace(b"ms=100", b"ms=101"), "mismatch"),
    (adc(1) + FIRST.replace(b"J7_ONLY", b"BOTH_LOW"), "mismatch"),
    (adc(1) + FIRST.replace(b"11721", b"11722"), "mismatch"),
    (adc(1) + FIRST + adc(3), "expected a complete run"),
    (adc(1) + FIRST + adc(2).replace(b"ms=200", b"ms=199"), "inconsistent board time"),
    (adc(1) + FIRST + adc(1), "expected a complete run"),
    (adc(2) + SECOND, "expected a complete run"),
    (STABLE + b"ADC_BLOCK,valid=0,reason=k1_uart\r\n", "ADC fault k1_uart"),
    (b"IMU_GYRO,ERROR,first_int_timeout\n", "no ADC blocks"),
])
def test_no_silent_success(raw, error):
    with pytest.raises(ValueError, match=error):
        check_capture(BytesIO(raw), 1508)
