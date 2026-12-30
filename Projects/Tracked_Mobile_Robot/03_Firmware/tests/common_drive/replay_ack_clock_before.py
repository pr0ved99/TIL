"""Opt-in comparison against the pre-fix ACK clock. Local Git history, simulated STM32."""

from pathlib import Path
import subprocess
import sys

import pytest

TESTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTS / "track_183"))
from test_drive_ack_clock import through_14, frames  # noqa: E402, F401
from test_track183 import boards, bridge, c25, gate, profile, driver as native_driver  # noqa: E402, F401

# Imported pytest fixtures are requested by parameter name.
# ruff: noqa: F811
BEFORE = "cf2df20fb2f461f0909a94407f0238c49d0a88ed"


@pytest.fixture(scope="module")
def driver(native_driver, profile):
    # ground_hal.c uses quoted includes. Only its temporary copies see the old code.
    root = native_driver.parent
    for name in ("uart_mvp_protocol.c", "air48.inc", "drive_runtime.inc"):
        (root / name).write_bytes(
            subprocess.check_output(["git", "show", f"{BEFORE}:./{name}"], cwd=c25.CORE / "Src")
        )
    exe = root / "prior"
    subprocess.run(
        [
            *c25.FLAGS,
            profile.flag,
            "-I",
            root,
            "-I",
            TESTS,
            "-I",
            TESTS / "k1_voltage_c24",
            "-I",
            c25.CORE / "Src",
            TESTS / "ground_pi_179/stm.c",
            c25.CORE / "Src/k1_voltage.c",
            "-o",
            exe,
        ],
        check=True,
        timeout=30,
    )
    return exe


@pytest.mark.parametrize("busy", [19, 20, 25])
def test_before(boards, frames, busy):
    stm, _ = boards
    through_14(stm, frames, busy)
    for t in range(1301, 1337):
        stm(t)
        assert stm.status[1] == "1"
    assert any(",OUTPUT_OFF,TARGET_EXPIRED," in r for r in stm(1337))
    assert stm.status[1:] == ["0", "0", "0", "target_expired", "1000", "1337"]
    assert not any(",ACCEPTED," in r for r in stm(1344, frames[15]))
    assert stm.status[1:4] == ["0", "0", "0"]
