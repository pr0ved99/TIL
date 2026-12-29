"""Recheck the archived ROOM-02 commands on the host. No device or ROS I/O.

The archived receiver isolates the normal command modules. It does not
exercise the installed duty-test firmware's command admission path.
"""
from contextlib import contextmanager
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = ROOT / "assets/logs/sensor_design/2026-12-14_sensor_link_31"
sys.path.insert(0, str(ARCHIVE))
import native
import replay

# The 31st run used the normal CMD protocol. The current TRK183 sensor-link
# build deliberately rejects ARM/CMD. Never change its flags to run a replay.
REFERENCE = "7ccb5ba840c1d3f393d3f4e9d3e1e3860f52f3eb"


@contextmanager
def host_modules():
    """Build the historical PC receiver from one Git revision, without checkout."""
    with tempfile.TemporaryDirectory(prefix="tmr-room02-inputs-") as folder:
        def snapshot(path):
            rel = path.relative_to(ROOT).as_posix()
            result = subprocess.run(
                ["git", "show", f"{REFERENCE}:./{rel}"], cwd=ROOT,
                capture_output=True, timeout=10,
            )
            if result.returncode:
                raise RuntimeError(f"ROOM-02 replay needs {REFERENCE}:{rel} in local Git history")
            # native.py imports the mock HAL and reads receiver.c by its original
            # path. Verify the fixture files rather than mixing two revisions.
            if path in native.EXTRA[2:]:
                if path.read_bytes() != result.stdout:
                    raise ValueError(f"Host fixture differs from {REFERENCE}: {rel}")
                return path
            target = Path(folder) / path.name
            target.write_bytes(result.stdout)
            return target

        sources = [snapshot(path) for path in native.SOURCES]
        extra = [snapshot(path) for path in native.EXTRA]
        with patch.object(native, "SOURCES", sources), patch.object(native, "EXTRA", extra):
            yield


def check(output):
    print(f"Historical ROOM-02 host receiver {REFERENCE[:8]} (not TRK183)")
    with host_modules():
        replay.evaluate(output)

    def compare(relative):
        if (output / relative).read_bytes() != (ARCHIVE / "results" / relative).read_bytes():
            raise ValueError(f"{relative} differs from the archived run")

    compare(Path("vectors.csv"))
    for name in ("nav_silence", "owner_closed", "pc_silent", "uart_lost"):
        compare(Path("faults") / f"{name}.csv")

    for case in replay.CASES:
        for filename in ("conversion.csv", "native.csv"):
            compare(Path(case) / filename)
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
