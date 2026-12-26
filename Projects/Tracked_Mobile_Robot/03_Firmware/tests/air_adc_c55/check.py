"""Check the installed C-48 guide, the C-55 source edits and the PC test suite."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from air_drive_c48.check import check_guide, main

FILES = {"stm32_uart_mvp/Core/Src/" + name for name in (
    "air48_port.h", "air48.inc", "k1_runtime.inc", "main.c", "uart_mvp_protocol.c",
)}


def current():
    check_guide(HERE, "950eb31a", FILES, set(), revision=None, label="C-55")


if __name__ == "__main__":
    main(current)
