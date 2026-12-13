"""SENSOR-LINK-09 offline replay. Separate normal startup, a recovery attempt and fresh gyro data."""
import importlib.util
import json
import re
import sys
from pathlib import Path

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base.parents[3] / "05_ROS2_Integration/bench/encoder_odom"))
spec = importlib.util.spec_from_file_location(
    "stationary06", base.parent / "2026-12-13_sensor_link_06" / "check_run.py")
stationary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stationary)


def evidence(path):
    stationary.root = path
    read = stationary.compare.read
    usb = read(path, "usb.log").split(b"\n")
    boots = [i for i, line in enumerate(usb) if line.startswith(b"ENC_SELF_TEST,")]
    if not boots:
        raise ValueError("No STM32 startup captured")
    last = boots[-1]
    prev = boots[-2] if len(boots) > 1 else -1
    prefix = usb[prev+1:last]
    events = [(i+1, line.rstrip(b"\r").decode("utf-8", "replace"))
              for i, line in enumerate(usb[:last+1])
              if any(tag in line for tag in (b"IMU_PKT,", b"IMU_GYRO,TX_", b"IMU_GYRO,ERROR,",
                                              b"IMU_SKIP,", b"IMU_RECOVERY,", b"ENC_SELF_TEST,"))]
    recovery = [i for i, line in enumerate(prefix)
                if b"IMU_RECOVERY,first_int_timeout,reset_tx_ok" in line]
    advert = [i for i, line in enumerate(prefix) if b"IMU_PKT," in line
              and b",ch=0," in line and b"data0=00" in line]
    configured = [i for i, line in enumerate(prefix) if b"IMU_GYRO,TX_OK" in line]
    ordered = (len(recovery) == len(advert) == len(configured) == 1
               and recovery[0] < advert[0] < configured[0])
    data = [json.loads(line) for line in read(path, "status.ndjson").splitlines()]
    before, after = [json.loads((path / file).read_text())["response"]
                     for file in ("first_status.json", "after_stm.json")]
    statuses = [after] + [row["status"] for row in data]
    nulls = sum(s.get("gyro") is None for s in statuses[1:])
    if not nulls and any(line.startswith(b"IMU_GYRO,rx_ms=") for line in usb[last+1:]):
        report = stationary.check()
    else:
        report = {"tel": stationary.compare.TEL["measure"](data), "checks": {"full_gyro":False}}
    checks = report["checks"]
    checks["same_esp_boot"] = all(v["boot_id"] == before["boot_id"] and
                                  v["uptime_ms"] > before["uptime_ms"] for v in statuses)
    checks["stm_clock_restarted"] = after["stm_t_ms"] < before["stm_t_ms"]
    checks["stationary_estop"] = all(
        v["state"] == "FAULT" and v["reason"] == "ESTOP_ACTIVE"
        and not v["encoder_arm_valid"] and v["command_age_ms"] == 4294967295
        and all(v[k] == 0 for k in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps",
                                   "left_cps", "right_cps")) for v in statuses)
    checks["no_drop_or_error"] = all(v["drop"] == v["err"] == 0 for v in statuses)
    report["startup"] = {"before_stm_ms":before["stm_t_ms"], "after_stm_ms":after["stm_t_ms"],
                         "events_lf_1_based":events, "recovery_tx_ok_in_final_boot":len(recovery),
                         "reset_then_advert_then_set":ordered, "websocket_rows":len(data),
                         "null_gyro_rows":nulls}
    if any(b"IMU_SKIP," in line for line in usb):
        skips = [i for i, line in enumerate(prefix) if b"IMU_SKIP,ch=3," in line]
        pkt = [i for i, line in enumerate(prefix) if b"IMU_PKT," in line]
        first = next((i + 1 for i in range(last + 1, len(usb))
                      if stationary.compare.GYRO.fullmatch(usb[i].rstrip(b"\r"))), None)
        report["startup"]["continuation"] = {
            "skips_in_final_boot": len(skips),
            "first_gyro_lf_line_after_selftest": first,
            "skip_packet_set_then_sample": bool(skips and len(pkt) == len(configured) == 1
                                                 and skips[-1] < pkt[0] < configured[0] and first)}
        if skips and pkt:
            skipped = re.search(rb"IMU_SKIP,ch=3,len=(\d+),seq=(\d+)", prefix[skips[-1]])
            received = re.search(rb"IMU_PKT,len=(\d+),ch=3,seq=(\d+),data0=([A-F0-9]{2})", prefix[pkt[0]])
            evidence = report["startup"]["continuation"]
            if skipped and received:
                evidence.update(skipped_len=int(skipped[1]), skipped_seq=int(skipped[2]),
                                following_len=int(received[1]), following_seq=int(received[2]))
                checks["next_channel3_seq"] = (int(received[2]) - int(skipped[2])) % 256 == 1
            checks["skip_then_stream"] = evidence["skip_packet_set_then_sample"] and not nulls
    return report


if __name__ == "__main__":
    print(json.dumps(evidence(base / sys.argv[1]),indent=2))
