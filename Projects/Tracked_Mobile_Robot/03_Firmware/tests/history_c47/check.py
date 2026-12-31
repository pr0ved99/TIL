"""Reconstruct the three ESP32 files from the guide and run only the PC tests."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from air_drive_c48.check import FW, check_guide as compare_guide

BASE = "093b1221"
REVISION = "8f67791e"
FILES = {"esp32_wifi_link/main/" + f for f in
         ("ui/link44.inc", "ui/duty_page.inc", "bench/bench_web.inc")}
TESTS = [
    "k1_voltage_c24", "k1_voltage_c25", "current_adc_c29", "temperature_adc_c32",
    "sensor_drive_c38", "sensor_link_c39/cases.py", "air_sensor_c40", "sensor_link_c41/test_c41.py",
    "air_owner_c42", "air_link_c43", "air_link_c44", "imu_c45", "history_c47",
    "../../04_PC_Serial_Control/tests/test_monitor_c46.py",
    "../../04_PC_Serial_Control/tests/test_link_history_c47.py",
]


def check_guide(installed=False):
    # The C-47 line numbers predate the C-48 selector and the duty176.inc split.
    compare_guide(HERE, BASE, FILES, set(), None if installed else REVISION, "C-47")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", type=Path, help="Check the user's existing BIN and sibling ELF")
    parser.add_argument("--guide-only", action="store_true")
    parser.add_argument("--installed", action="store_true",
                        help="also require the current source files to match C-47 exactly")
    args = parser.parse_args()
    check_guide()
    if args.installed or args.bin:
        check_guide(installed=True)
    if not args.guide_only:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        if args.bin:
            env["TMR_C47_BIN"] = str(args.bin.resolve())
        sys.exit(subprocess.call([sys.executable, "-B", "-m", "pytest", "-q", "-p",
                                  "no:cacheprovider", "--tb=short", *TESTS], cwd=FW/"tests", env=env))
