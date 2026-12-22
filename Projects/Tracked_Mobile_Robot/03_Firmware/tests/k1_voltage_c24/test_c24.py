"""PC-only C-24 integration tests. No board toolchain, serial port or network."""
import csv
from decimal import Decimal
from pathlib import Path
import re
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
DATA = PROJECT / "assets/logs/pcb_design/2026-12-22_first_board"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(DATA))
from test_sensor_link_bench import BASE_CASES, CORE, native_fixture
from replay_k1_states import DOWN, UP, replay


@pytest.fixture(scope="module")
def binary():
    assert re.search(r"^#define\s+TMR_K1_RUNTIME_ENABLED\s+1U\b",
                     (CORE / "Inc/main.h").read_text(), re.M)
    with native_fixture(CORE, "cc") as executable:
        yield executable


@pytest.mark.parametrize("scenario", BASE_CASES + (
    "uart_busy", "adc_start", "timer_start", "adc_error", "overrun", "stream_off",
    "no_block", "timer_lost", "wrong_half", "wrong_position", "missed", "overwrite",
    "irq_during_read", "seq_wrap", "lag", "zero_ref", "both_high", "late_first"))
def test_running_loop(binary, scenario):
    subprocess.run([binary, scenario], check=True, cwd=binary.parent, timeout=5)


def test_c22_replay_both_dma_halves(binary):
    log = DATA / "adc_k1_relay_202419.log"
    inputs, expected = [], []
    for status, row in replay(log):
        assert int(row["vrefint_cal_counts"]) == 1508
        adc = [int(Decimal(row[key]) * 100)
               for key in ("pa4_counts", "vrefint_counts", "pb0_counts")]
        inputs.append(" ".join(map(str, (row["seq"], row["board_ms"], *adc))))
        uv = [str(int(Decimal(row[key]) * 1_000_000)) for key in ("vdda_v", UP, DOWN)]
        expected.append([row["seq"], row["board_ms"], *uv, status.state, status.reason])
    # The boot diagnostic precedes TIM2 start. Align to one period before block 1.
    inputs.insert(0, str(int(expected[0][1]) - 100))
    out = subprocess.check_output([binary, "replay"], cwd=binary.parent,
                                  input="\n".join(inputs) + "\n", text=True, timeout=15)
    actual = list(csv.reader(out.splitlines()))
    assert len(actual) == len(expected) == 5179
    changes = []
    for i, (got, want) in enumerate(zip(actual, expected, strict=True)):
        assert got == want, (i, got, want)
        if i == 0 or got[5:] != actual[i - 1][5:]:
            changes.append([got[0], got[1], got[5], got[6] or "-", got[3], got[4]])
    with log.with_suffix(".csv").open() as source:
        recorded = [r[2:] for r in list(csv.reader(source))[1:]]
    assert len(changes) == 15 and changes == recorded


def syntax(tmp, flags):
    # Keep the first main.h local to the temporary source to select the profile.
    source = (CORE / "Src/main.c").read_text()
    header = (CORE / "Inc/main.h").read_text()
    for key, value in flags.items():
        pattern = rf"^(#define[ \t]+{key}[ \t]+)[01]U\b"
        header, nh = re.subn(pattern, rf"\g<1>{value}U", header, flags=re.M)
        source, ns = re.subn(pattern, rf"\g<1>{value}U", source, flags=re.M)
        assert nh + ns == 1, key
    (tmp / "main.h").write_text(header)
    (tmp / "main.c").write_text(source)
    args = ["gcc", "-std=gnu11", "-Wall", "-Werror", "-fsyntax-only",
            "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", CORE / "Inc", "-I", CORE / "Src"]
    for folder in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                   "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        args += ["-isystem", CORE.parent / "Drivers" / folder]
    return subprocess.run([*args, tmp / "main.c"], capture_output=True, text=True, timeout=10)


def test_c20_still_selectable(tmp_path):
    result = syntax(tmp_path, {
        "TMR_K1_RUNTIME_ENABLED": 0, "TMR_ADC_BENCH_ENABLED": 1,
        "TMR_SENSOR_LINK_BENCH_ENABLED": 0, "TMR_GYRO_STREAM_ENABLED": 0,
        "TMR_LINK_DIAGNOSTICS_ENABLED": 0, "TMR_DUTY_BENCH_ENABLED": 0,
    })
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("flag,value,reason", [
    ("TMR_K1_RUNTIME_ENABLED", 2, "Invalid K1 runtime setting"),
    ("TMR_SENSOR_LINK_BENCH_ENABLED", 0, "K1 runtime requires"),
    ("TMR_DUTY_BENCH_ENABLED", 1, "K1 runtime requires"),
    ("TMR_LINK_DIAGNOSTICS_ENABLED", 0, "K1 runtime requires"),
    ("TMR_GYRO_STREAM_ENABLED", 0, "K1 runtime requires"),
    ("TMR_ADC_BENCH_ENABLED", 1, "Sensor link requires"),
    ("MOTOR_OUTPUT_PIN_TEST_ENABLED", 1, "Sensor link requires"),
    ("MOTOR_FAULT_INJECTION_TEST_ENABLED", 1, "Sensor link requires"),
])
def test_forbidden_combination(tmp_path, flag, value, reason):
    result = syntax(tmp_path, {flag: value})
    assert result.returncode != 0 and reason in result.stderr, result.stderr
