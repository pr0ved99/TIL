"""Shared PC syntax and mock-peripheral checks for ADC recording guides."""
from contextlib import contextmanager
from pathlib import Path
import re
import subprocess

from test_sensor_link_bench import CORE, native_fixture


TESTS = Path(__file__).resolve().parent


def layout(text):
    """Fold indentation and brace layout only for comparison. Keep USB literals exact."""
    return re.sub(r'"(?:\\.|[^"\\])*"|\s+',
                  lambda m: m[0] if m[0].startswith('"') else " ", text).strip()


@contextmanager
def adc_host(core, harness):
    args = ["cc", "-std=gnu11", "-fsyntax-only", "-Wall", "-Werror",
            "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", core / "Inc"]
    # C-29/C-32 use a temporary Core without its sibling shared directory.
    # Keep the copy first and resolve relative shared headers from the real tree.
    if core != CORE:
        args += ["-I", CORE / "Src"]
    for folder in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                   "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        args += ["-isystem", CORE.parent / "Drivers" / folder]
    subprocess.run([*args, core / "Src/main.c", core / "Src/uart_mvp_protocol.c"], check=True, timeout=15)
    with native_fixture(core, "cc") as base:
        exe = base.parent / harness.parent.name
        subprocess.run(["cc", "-std=c11", "-Wall", "-Werror", "-O1", "-fsanitize=undefined",
                        "-fno-sanitize-recover=all", "-I", base.parent, "-I", TESTS,
                        "-I", TESTS / "k1_voltage_c24", harness, core / "Src/k1_voltage.c",
                        "-o", exe], check=True, timeout=20)
        yield exe
