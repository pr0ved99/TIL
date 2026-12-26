"""Check the archived C-48 and C-55 guides and run the PC test suite."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from air_drive_c48.check import check_guide, main

FILES = {"stm32_uart_mvp/Core/Src/" + name for name in (
    "air48_port.h", "air48.inc", "k1_runtime.inc", "main.c", "uart_mvp_protocol.c",
)}


def archived():
    check_guide(HERE, "950eb31a", FILES, set(), revision="962a00a6", label="C-55")


if __name__ == "__main__":
    main(archived)
