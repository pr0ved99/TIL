"""Keep the UART, controller and K1 callback names from the same pre-rename revision."""
import subprocess
from pathlib import Path

FW = Path(__file__).resolve().parents[2]


def restore_drive_sources(src, revision):
    """Replace only files in the disposable native_driver fixture."""
    firmware = src.parents[2]
    assert firmware.resolve() != FW and (firmware / "shared").is_dir()
    for folder, names in (
        ("stm32_uart_mvp/Core/Src", (
            "uart_mvp_protocol.c", "air48.inc", "drive_runtime.inc",
            "ground179.inc", "track183.inc", "air48_port.h", "k1_runtime.inc",
        )),
        ("shared", ("air48.h", "track183.h")),
    ):
        for name in names:
            path = Path(folder) / name
            (firmware / path).write_bytes(subprocess.check_output(
                ["git", "show", f"{revision}:./{path}"], cwd=FW, timeout=10))
