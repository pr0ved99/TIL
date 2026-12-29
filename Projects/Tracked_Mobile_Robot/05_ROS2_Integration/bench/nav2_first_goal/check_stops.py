"""Fault injection against the local pipe only. No ROS or hardware required."""
import csv
import json
from pathlib import Path
import signal
import subprocess
import sys
import time

from run_live import receiver, record
from check_replay import REFERENCE
from bridge import INPUT_EXPIRY_MS, incompatible, mapped, track_targets


ZERO = (0.,) * 6
FORWARD = (.08, 0, 0, 0, 0, 0)
CONFLICT = (.06, 0, 0, 0, 0, .39)


def wait_for_motion(folder):
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        with (folder/"native.csv").open() as f:
            if any(r["event"] == "CMD" and r["vx_mmps"] == "80"
                   and int(r["left_pwm"] or 0) > 0 and int(r["right_pwm"] or 0) > 0
                   for r in csv.DictReader(f)):
                return
        time.sleep(.002)
    raise TimeoutError("No initial motion")


def interrupt(folder, case):
    # The only writer is a private subprocess. Its death closes the pipe
    # without sending a zero, a DISARM or a normal shutdown notification.
    with subprocess.Popen(["/bin/cat"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as writer:
        try:
            with receiver(folder, stdin=writer.stdout):
                writer.stdin.write(record(1, FORWARD))
                writer.stdin.flush()
                wait_for_motion(folder)
                if case == "killed":
                    writer.kill()
                    assert writer.wait(timeout=2) == -signal.SIGKILL
                    return
                if case == "silent":
                    time.sleep((INPUT_EXPIRY_MS+60)/1000)
                elif case in ("zero", "cancel"):
                    reason = "cancel" if case == "cancel" else "forward"
                    writer.stdin.write(record(2, ZERO, reason=reason))
                elif case == "rival":
                    writer.stdin.write(record(2, FORWARD, owner=2))
                elif case == "duplicate":
                    writer.stdin.write(record(1, FORWARD))
                elif case == "reversal":
                    writer.stdin.write(record(2, CONFLICT))
                else:
                    raise ValueError(case)
                writer.stdin.flush()
                time.sleep(.02)
                # Fresh movement after the fault may not restart a closed trial.
                writer.stdin.write(record(3, FORWARD))
                writer.stdin.close()
                assert writer.wait(timeout=2) == 0
        finally:
            if writer.poll() is None:
                writer.kill()


def check(output):
    print(f"Historical ROOM-02 host receiver {REFERENCE[:8]} (not TRK183)")
    assert incompatible(60,390)
    print("Conflict",track_targets(60,390),"mm/s",mapped(60,390),"permille")
    for case, expected in (("zero","zero"), ("cancel","cancel"),
                           ("silent","expired"), ("rival","identity_or_age"),
                           ("duplicate","identity_or_age"), ("reversal","opposite_track"),
                           ("killed","owner_closed")):
        folder = output/case
        interrupt(folder,case)
        data = json.loads((folder/"receiver.json").read_text())
        assert data["commands"] == 1 and data["reason"] == expected
        assert data["final"] == "DISARMED" and data["replay"] == "REPLAY_REJECTED"
        if case == "silent":
            assert data["stop_ms"] >= INPUT_EXPIRY_MS
        print(case, expected, data["stop_ms"], "ms since input, stopped, replay rejected")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        sys.exit("Specify a fresh output directory with assertions enabled")
    check(Path(sys.argv[1]))
