"""SENSOR-LINK-08. Offline comparison of startup and stationary telemetry after enabling PWM init."""
import importlib.util
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "stationary06", root.parents[1] / "2026-12-13_sensor_link_06" / "check_run.py")
stationary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stationary)
stationary.root = root
sys.path.insert(0, str(root.parents[4] / "05_ROS2_Integration/bench/encoder_odom"))


def check():
    report = stationary.check()
    checks = report["checks"]
    before, after = (json.loads((root / name).read_text())["response"]
                     for name in ("first_status.json", "after_stm.json"))
    packets = [json.loads(line)["status"] for line in
               stationary.compare.read(root, "status.ndjson").splitlines()]
    values = [after, *packets]
    # The USB hub powered both boards down. The STM-only recovery test in
    # run02 left a short STM uptime, so use USB startup markers to check boot.
    del checks["same_esp_boot"]
    checks["esp_reboot"] = (after["boot_id"] != before["boot_id"] and
                            all(v["boot_id"] == after["boot_id"] for v in values))
    checks["startup_observed"] = len(report["gyro"]["boot_selftest_lines"]) == 1
    checks["stm_clock_restarted"] = (after["stm_t_ms"] < before["stm_t_ms"]
                                      and after["stm_t_ms"] <= packets[0]["stm_t_ms"])
    checks["startup_and_run_inhibited"] = all(
        v["state"] == "FAULT" and v["reason"] == "ESTOP_ACTIVE"
        and not v["encoder_arm_valid"] and v["command_age_ms"] == 4294967295
        and all(v[k] == 0 for k in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps",
                                   "left_cps", "right_cps")) for v in values)
    checks["no_reported_output"] = all(
        v["left_pwm"] == v["right_pwm"] == 0 for v in [before, *values])
    checks["no_rx_drop_or_error"] = all(v["drop"] == v["err"] == 0 for v in values)
    checks["counters_unchanged"] = all(
        v["err"] == after["err"] and v["drop"] == after["drop"] for v in values)
    report["startup"] = {"before_stm_ms": before["stm_t_ms"], "after_stm_ms": after["stm_t_ms"],
                         "websocket_rows": len(packets)}
    return report


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
