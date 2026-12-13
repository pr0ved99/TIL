"""SENSOR-LINK-06. Reuse the 03 comparison, with only the STM32 restarted."""
from pathlib import Path
import json
import bisect
import csv
import datetime
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "2026-12-13_sensor_link_03"))
import compare
import timing


def replay_audit(events):
    """Pair the first WebSocket appearance with the USB read containing the line end."""
    sys.path.insert(0, str(root.parents[3] / "05_ROS2_Integration/bench/encoder_odom"))
    from wifi_samples import Receiver

    reads = list(csv.DictReader(compare.read(root, "usb-read.csv").decode().splitlines()))
    offsets = []
    for row in reads:
        offsets.append((offsets[-1] if offsets else 0) + int(row["bytes"]))
    stamps = {}
    end = 0
    for line in compare.read(root, "usb.log").splitlines(keepends=True):
        end += len(line)
        if line.startswith(b"ENC_SELF_TEST,"):
            stamps.clear()
        match = compare.GYRO.fullmatch(line.rstrip(b"\r\n"))
        if match:
            read = reads[bisect.bisect_left(offsets, end)]
            stamps[int(match[1]), int(match[2])] = int(read["pc_epoch_ns"]) / 1e6
    assert end == offsets[-1]
    receiver = Receiver()
    previous = 0
    gaps, late, published = [], [], []
    for i, event in enumerate(events, 1):
        status, pc = event["status"], event["elapsed_ms"]
        if pc - previous > 100:
            gaps.append([i, round(pc - previous, 3)])
        previous = pc
        _, decision = receiver.feed(pc, status)
        if decision.reason == "repeat":
            continue
        g = status["gyro"]
        ws = datetime.datetime.fromisoformat(event["pc_time"]).timestamp() * 1000
        dt = ws - stamps[g["rx_ms"], g["seq"]]
        if dt > 250:
            late.append(dict(row=i, seq=g["seq"], relative_ms=round(dt, 3), reason=decision.reason))
        if decision.reason == "publish":
            published.append(dt)
    return dict(gaps_row_ms=gaps, above_250_ms=late, accepted=len(published),
                max_accepted_relative_ms=round(max(published), 3))


def check():
    first = json.loads((root / "first_status.json").read_text())["response"]
    rows = [json.loads(line) for line in compare.read(root, "status.ndjson").splitlines()]
    report = compare.analyze(root)
    checks = report["checks"]
    # 03 also flashed ESP32. For 06 the ESP32 is expected to stay up.
    checks["same_esp_boot"] = (not checks.pop("boot_change") and
                               rows[0]["status"]["uptime_ms"] > first["uptime_ms"])
    checks["stm_clock_restarted"] = rows[0]["status"]["stm_t_ms"] < first["stm_t_ms"]
    tel = report["tel"]
    checks["all_tel_seen"] = tel["intermediate_tel_not_in_snapshots"] == 0
    checks["command_age_unset"] = all(e["status"]["command_age_ms"] == 4294967295 for e in rows)
    checks["stationary_estop"] = all(e["status"]["state"] == "FAULT" and
                                      e["status"]["reason"] == "ESTOP_ACTIVE" for e in rows)
    report["timing"] = timing.measure(root)
    usb = compare.read(root, "usb.log").splitlines()
    last = report["gyro"]["boot_selftest_lines"][-1]
    boot_lines = [m for row in usb[last:] if (m := compare.LINK.fullmatch(row))]
    report["usb_since_selftest"] = {
        "reports": len(boot_lines),
        "imu_states": sorted({m[4].decode() for m in boot_lines}),
        "usb_err": compare.bounds(int(m[5]) for m in boot_lines),
        "poll_max_ms": max(int(m[1]) for m in boot_lines),
        "enc_max_ms": max(int(m[2]) for m in boot_lines)
    }
    checks["no_usb_loss_since_selftest"] = all(int(m[5]) == 0 for m in boot_lines)
    audit = replay_audit(rows)
    report["offline_replay"] = audit
    checks["delayed_samples_held"] = (len(audit["above_250_ms"]) == report["timing"]["relative_above_250ms"]
                                    and all(v["reason"] != "publish" for v in audit["above_250_ms"]))
    return report


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
