"""Opt-in comparison against the pre-fix first ARMED TEL. Local Git history, simulated STM32."""

from pathlib import Path
import subprocess
import sys

import pytest

TESTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTS / "track_183"))
from test_drive_arm_edge import begin_edge, decision  # noqa: E402
from test_track183 import (  # noqa: E402, F401
    boards,
    bridge,
    c25,
    gate,
    old,
    profile,
    driver as native_driver,
)

# Imported pytest fixtures are requested by parameter name.
# ruff: noqa: F811
BEFORE = "744dc8700e77bf0f337a167a4ccb3425e01b626a"


@pytest.fixture(scope="module")
def driver(native_driver, profile):
    # ground_hal.c uses quoted includes. Only its temporary copies see the old code.
    root = native_driver.parent
    for name in ("uart_mvp_protocol.c", "air48.inc", "drive_runtime.inc"):
        (root / name).write_bytes(
            subprocess.check_output(
                ["git", "show", f"{BEFORE}:./{name}"], cwd=c25.CORE / "Src"
            )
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


@pytest.mark.parametrize("who", [1, 2], ids=["browser", "ros2"])
@pytest.mark.parametrize("fresh", [False, True])
def test_before(boards, who, fresh):
    stm, esp = boards
    req, (tel,), _ = begin_edge(boards, who, fresh=fresh)
    assert "t_ms=400,state=ARMED,reason=NONE,command_age_ms=2," in tel
    if fresh:
        assert (
            "encoder_t_ms=400," in tel
            and "encoder_arm_valid=1,encoder_arm_seq=73," in tel
        )
        assert not esp(960, tel)
        assert esp(963, req)[0] == "WS 1"
        assert decision(esp, 964) == "accepted"
    else:
        assert (
            "encoder_t_ms=395," in tel
            and "encoder_arm_valid=0,encoder_arm_seq=0," in tel
        )
        assert esp(960, tel) == ["\x18", "DISARM,seq=4167"]
        assert old.snapshot(esp, 962, who)["reason"] == "link_inputs"
        assert esp(963, req) == ["WS 0"]
        assert decision(esp, 964) == "owner"
        for t in range(405, 445, 5):
            stm(t)
        stm(445, "$")
        assert stm.status[1:5] == ["0", "0", "0", "cancel"]
