"""Recheck the archived ROOM-02 commands on the host. No device or ROS I/O.

The archived receiver isolates the normal command modules. It does not
exercise the installed duty-test firmware's command admission path.
"""
from contextlib import contextmanager
import csv
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = ROOT / "assets/logs/sensor_design/2026-12-14_sensor_link_31"
sys.path.insert(0, str(ARCHIVE))
import native
import replay

extract = native.between


def extract_parser(source, start, end):
    # Two versions of PAGE now follow the parser. Stop before their #if.
    if end == "static const char PAGE[]" and source.count(end) == 2:
        end = "#if TMR_ESP_DUTY_BENCH_ENABLED\n" + end
    return extract(source, start, end)


@contextmanager
def host_modules():
    # The current UART parser includes both headers. Copy them to the host
    # fixture without editing the source tree or the signed-off test archive.
    headers = [native.STM / "Inc" / h for h in ("duty_uart.h", "duty_trial.h")]
    with patch.object(native, "between", extract_parser), patch.object(
        native, "SOURCES", native.SOURCES + headers
    ):
        yield


def check(output):
    with host_modules():
        replay.evaluate(output)

    for case in replay.CASES:
        for filename in ("conversion.csv", "native.csv"):
            actual = output / case / filename
            reference = ARCHIVE / "results" / case / filename
            if actual.read_bytes() != reference.read_bytes():
                raise ValueError(f"{case}/{filename} differs from the archived run")
        with (output / case / "conversion.csv").open(newline="") as f:
            commands = list(csv.DictReader(f))
        steering = sum(
            float(row["ideal_left_mm_s"]) != float(row["ideal_right_mm_s"])
            for row in commands
        )
        with (output / case / "native.csv").open(newline="") as f:
            last = list(csv.DictReader(f))[-1]
        if (last["state"], last["left_pwm"], last["right_pwm"]) != ("DISARMED", "0", "0"):
            raise ValueError(f"{case} did not end disarmed with zero output")
        print(f"{case}: unequal track targets {steering}/{len(commands)}, final DISARMED 0/0")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O so the archived test assertions are enabled.")
    with tempfile.TemporaryDirectory(prefix="tmr-nav2-replay-") as folder:
        check(Path(folder))
