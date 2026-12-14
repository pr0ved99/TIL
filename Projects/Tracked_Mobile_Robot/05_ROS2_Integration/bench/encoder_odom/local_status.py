"""Inspect a running status_view.py file on this PC, without opening an ESP32 connection."""

from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
import time

from wifi_samples import HOLD_MS, uint


def latest(file, boot=None):
    # A terminal "closed" line takes precedence. Never search backwards for a better state.
    with file.open("rb") as stream:
        stream.seek(max(0, stream.seek(0, 2) - 16384))
        tail = stream.read()
    if not tail.endswith(b"\n"):
        raise ValueError("Empty or incomplete status log")
    record = json.loads(tail.splitlines()[-1])
    if record.get("closed"):
        raise ValueError("Control window or WebSocket closed")
    age_ms = (time.monotonic_ns() - uint(record, "monotonic_ns", 64)) / 1e6
    # A saved file from another PC boot could have a plausible monotonic timestamp.
    wall_ms = (datetime.now(timezone.utc) - datetime.fromisoformat(record["pc_time"])).total_seconds() * 1000
    if not (0 <= age_ms <= HOLD_MS and 0 <= wall_ms <= HOLD_MS):
        raise ValueError("Old or inconsistent PC timestamps")
    s = record["status"]
    if boot is not None and uint(s, "boot_id") != boot:
        raise ValueError("ESP32 boot changed")
    if (s["source"] != "STM_UART" or s["startup_state"] != "READY"
            or s["stm_connected"] is not True or s["stm_stale"] is not False
            or uint(s, "stm_age_ms") + age_ms >= uint(s, "stm_age_limit_ms")):
        raise ValueError("STM32 telemetry unavailable or stale")
    # Report the actual state even when the PWM and speed happen to be zero.
    keys = ("boot_id", "state", "reason", "left_pwm", "right_pwm", "left_cps", "right_cps",
            "vx_mmps", "w_mradps", "err", "drop", "stm_age_ms")
    return dict(pc_time=record["pc_time"], pc_age_ms=round(age_ms, 2), **{k: s[k] for k in keys})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ui_log", type=Path)
    parser.add_argument("--boot", type=int, help="Expected boot ID from the start of this run")
    args = parser.parse_args()
    try:
        print(json.dumps(latest(args.ui_log, args.boot)))
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        parser.error(f"Local status unavailable ({exc}). Do not open a third connection.")
