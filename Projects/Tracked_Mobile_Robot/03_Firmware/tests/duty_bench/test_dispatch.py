"""Exercise the inactive duty profile on the PC without changing the board build."""
from pathlib import Path
import re
import shutil
import subprocess

import pytest


HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
CORE = FW / "stm32_uart_mvp/Core"


@pytest.mark.parametrize("diagnostics", [0, 1])
def test_duty_dispatch(tmp_path, diagnostics):
    # Inc headers refer to ../../../shared. Keep the original relative layout.
    inc = tmp_path / "stm32_uart_mvp/Core/Inc"
    shutil.copytree(CORE / "Inc", inc)
    shutil.copytree(FW / "shared", tmp_path / "shared")
    (inc / "stm32f4xx_hal.h").touch()
    header = inc / "main.h"
    text = header.read_text()
    for name, value in {"K1_RUNTIME": 1, "SENSOR_LINK_BENCH": 0, "DUTY_BENCH": 1,
                        "GYRO_STREAM": 0, "LINK_DIAGNOSTICS": diagnostics}.items():
        text, count = re.subn(rf"^(#define TMR_{name}_ENABLED\s+)[01]U\b",
                              rf"\g<1>{value}U", text, flags=re.M)
        assert count == 1, name
    header.write_text(text)

    # Reuse the simulated peripherals and C modules up to the UART dispatcher.
    fixture = (HERE.parent / "sensor_link_host_fixture.c").read_text()
    before, marker, _ = fixture.partition('#include "uart_mvp_protocol.c"')
    assert marker
    (tmp_path / "mock_uart.inc").write_text(before + marker + "\n")
    src = CORE / "Src"
    exe = tmp_path / "dispatch"
    subprocess.run(["cc", "-std=gnu11", "-Werror=implicit-function-declaration",
                    "-ffunction-sections", "-fdata-sections", "-Wl,--gc-sections",
                    "-I", tmp_path, "-I", inc, "-I", src, "-I", HERE.parent,
                    HERE / "dispatch.c", src / "duty_trial.c", src / "speed_controller.c",
                    "-o", exe], check=True, timeout=20)
    subprocess.run([exe], check=True, timeout=5)
