"""Native C/Node mocks only. Never compile an image or access a board."""

from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copytree, copy2
from subprocess import run
import sys

HERE = Path(__file__).resolve().parent
fw = HERE.parents[3] / "03_Firmware"


def check(root, cmd):
    print(cmd, flush=True)
    run([sys.executable, *(cmd.split())], cwd=root / "tests", check=True, timeout=90)


if __name__ == "__main__":
    for command in (
        "test_bno085_boot_continuation.py saved",
        "test_bno085_boot_recovery.py saved",
        "test_wasd_sensor_link.py --expected-bench 0",
        "test_wifi_curve_keys.py --saved",
    ):
        check(fw, command)
    with TemporaryDirectory() as tmp:
        # The SL02 / SL06 harness requires bench=1. Keep its original guard.
        print("Temporary bench-locked variant only", flush=True)
        root = Path(tmp) / "03_Firmware"
        log = "assets/logs/sensor_design/2026-12-13_sensor_link_01/continuous.log"
        (root.parent / log).parent.mkdir(parents=True)
        copy2(fw.parent / log, root.parent / log)
        for d in ("tests", "stm32_uart_mvp/Core", "esp32_wifi_link/main"):
            copytree(
                fw / d,
                root / d,
                ignore=lambda src, files: [f for f in files if "secret" in f or "local" in f],
            )
        h = root / "stm32_uart_mvp/Core/Inc/main.h"
        key = "#define TMR_SENSOR_LINK_BENCH_ENABLED "
        original = h.read_text()
        assert original.count(key + "0U") == 1
        h.write_text(original.replace(key + "0U", key + "1U"))
        check(root, "test_sensor_link_wifi.py")
        check(root, "test_sensor_link_split.py --saved")
