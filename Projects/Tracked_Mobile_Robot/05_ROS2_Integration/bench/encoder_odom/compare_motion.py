"""Replay saved carpet trials in memory. No ROS graph, hardware or network I/O."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean
import sys
from zipfile import ZipFile

from wheel_odom import PROJECT, WheelOdometry
from wifi_replay import messages
from wifi_samples import Receiver

sys.path.insert(0, str(PROJECT / "04_PC_Serial_Control/tools"))
sys.path.insert(0, str(PROJECT / "05_ROS2_Integration/bench/nav2_first_goal"))
from ground119 import recover, require
from wifi183 import History
from monitor_c46 import GYRO

LOG = PROJECT / "assets/logs/sensor_design"
TRK = LOG / "2026-12-29_sensor_link_183"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def histories(archive, prefix=""):
    h = History()
    with archive.open(prefix + "wire.jsonl") as raw:
        for line in raw:
            entry = json.loads(line)
            if "body" in entry:
                h.accept(entry["body"], entry["at"])
    return h


def recordings():
    for name in ("pi_fixed15_right", "wifi_carpet_12", "wifi_air_pivot_12"):
        folder = TRK / name
        path, = folder.glob("TMR_TRK183_*.json")
        with ZipFile(folder / "capture.zip") as archive:
            h = histories(archive, "wifi/" if name == "pi_fixed15_right" else "")
        yield name, read(path), h, None

    folder = TRK / "rotation_series"
    with ZipFile(folder / "capture.zip") as archive:
        logs = {n: histories(archive, prefix) for n, prefix in
                [(10, "wifi_10_12/"), (14, "wifi_14_16/")]}
        with (folder / "trials.csv").open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                i = int(row["session"])
                trial = json.loads(archive.read("browser/" + row["browser_file"]))
                require(trial["session"] == i, "wrong browser session")
                h = logs[10] if 10 <= i <= 12 else logs[14] if 14 <= i <= 16 else None
                yield f"R{i:02d}", trial, h, row

    for name in ("142", "143"):
        folder = LOG / ("2026-12-21_sensor_link_" + name)
        summary = read(folder / "summary.json")
        yield name, read(folder / summary["capture"]), None, summary


def gyro_trace(samples, first_pwm):
    """Integrate on the IMU reception clock, including the stationary tails."""
    quiet = [z for ms, z in samples if ms <= first_pwm - 150]
    require(len(quiet) >= 3, "missing pre-motion gyro baseline")
    bias = mean(quiet)
    rad = 0.0
    trace = [(samples[0][0], 0.0)]
    for (t0, a), (t1, b) in zip(samples, samples[1:]):
        require(0 < t1 - t0 <= 150, "gyro clock gap")
        rad += ((a + b) / 2 - bias) * (t1 - t0) / 1000
        trace.append((t1, math.degrees(rad)))
    raw = math.degrees(rad + bias * (samples[-1][0] - samples[0][0]) / 1000)
    return trace, raw, bias * 1000


def compare_wire(h, reports, gyro):
    """Match only the selected boot and segment, including all intermediate samples."""
    first = reports[0]
    tel = [r for r in h.rows if r and r["esp_boot"] == first["boot_id"]
           and r["stm_boot"] == first["pair41"]["stm"]
           and first["stm_t_ms"] <= r["ms"] <= reports[-1]["stm_t_ms"]]
    require(len(tel) == len(reports), "Wi-Fi coverage")
    for r, s in zip(tel, reports):
        require(r["boot"] == tel[0]["boot"] and r["ms"] == s["stm_t_ms"]
                and r["encoder_ms"] == s["encoder_t_ms"]
                and all(r[k] == s[k] for k in ("left_count", "right_count", "tel_count")),
                "Wi-Fi encoder mismatch")
    source = [(ms, seq, z) for _, boot, ms, seq, _, _, z in h.gyros
              if boot == tel[0]["boot"] and gyro[0][0] <= ms <= gyro[-1][0]]
    require(source == gyro, "Wi-Fi gyro mismatch")


def compare_usb(gyro, left, right):
    # Only the last STM boot in the fixed-FF archive belongs to this test.
    with ZipFile(TRK / "pi_fixed15_right/capture.zip") as archive:
        boot = archive.read("usb/raw.bin").rsplit(b"ENC_SELF_TEST", 1)[-1]
    samples, ticks = [], []
    for line in boot.splitlines(keepends=True):
        if m := GYRO.fullmatch(line):
            if gyro[0][0] <= int(m[1]) <= gyro[-1][0]:
                samples.append((int(m[1]), int(m[2]), int(m[5])))
        elif line.startswith(b"ENC,"):
            fields = dict(item.split(b"=") for item in line.strip().split(b",")[1:])
            if gyro[0][0] <= int(fields[b"t_ms"]) <= gyro[-1][0]:
                ticks.append((int(fields[b"tim3"]), int(fields[b"tim5"])))
    require(samples == gyro, "USB gyro mismatch")
    # No wrap in these stationary endpoints. TIM3 is forward negative.
    require(ticks and ticks[0][0] - ticks[-1][0] == left
            and ticks[-1][1] - ticks[0][1] == right, "USB encoder mismatch")


def convert(events, esp_boot, legacy):
    """Keep the two STM clocks independent and stop at discontinuities."""
    require(len(events) > 2, "no samples")
    rx, model = Receiver(), WheelOdometry()
    reports, gyro, rates, odom = [], [], [], []
    tel_gaps = 0
    for elapsed, status in events:
        require(status["boot_id"] == esp_boot, "ESP reboot")
        if not legacy:
            # During a test the offer may be STALE while STM telemetry is fresh.
            require(status["pair41"]["state"] != "RESTART", "STM reboot")
            require(status["pair41"]["stm"] == events[0][1]["pair41"]["stm"], "STM reboot")
        wheel, imu = rx.feed(elapsed, status)
        require(rx.epoch == 1, "clock rollback")
        for kind, decision in (("wheel", wheel), ("gyro", imu)):
            if decision.reason == "repeat":
                continue
            # UI 133 has jumps of two TEL numbers. Its endpoint comparison
            # never supplies increments to ROS or fabricates intermediate poses.
            if kind == "wheel" and legacy and decision.reason == "discontinuity":
                tel_gaps += 1
            else:
                require(decision.reason in ("baseline", "publish"), f"{kind} {decision.reason}")
            sample = decision.sample
            t = sample.ms
            if kind == "wheel":
                if reports:
                    dt = t - reports[-1]["encoder_t_ms"]
                    require(0 < dt <= 150, "encoder clock gap")
                reports.append(status)
                if legacy:
                    continue
                if decision.reason == "publish":
                    packet = dict(messages(model, kind, decision, t * 1_000_000))["/wheel/odom"]
                    require(packet.child_frame_id == "base_footprint", "unexpected frame")
                odom.append((t, math.degrees(model.yaw), model.x * 1000, model.y * 1000))
            else:
                gyro.append((t, sample.seq, sample.values[2]))
                packet = dict(messages(model, kind, decision, t * 1_000_000))["/imu/data"]
                rates.append((t, packet.angular_velocity.z))

    moving = [s["stm_t_ms"] for s in reports if s["left_pwm"] or s["right_pwm"]]
    require(bool(moving), "no drive reports")
    for s in reports[:2] + reports[-2:]:
        require(not any(s[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps")),
                "incomplete stationary windows")
    for key in ("left_count", "right_count"):
        require(reports[0][key] == reports[1][key] and reports[-1][key] == reports[-2][key],
                "unstable endpoint")
    t0 = moving[0]
    require(len({(s["left_count"], s["right_count"]) for s in reports
                 if s["stm_t_ms"] <= t0 - 150}) == 1, "motion during baseline")
    require(rates[-1][0] >= moving[-1] + 250, "missing gyro tail")
    angles, raw, bias = gyro_trace(rates, t0)
    return model, reports, gyro, odom, tel_gaps, moving, angles, raw, bias


def replay(name, data, wireless=None, reference=None):
    legacy = data.get("version") == 119
    if legacy:
        meta, _ = recover(data)
        require(meta["final_zero_confirmed"] and meta["terminal"] == "PASS"
                and meta["ui"] == 133 and meta["surface"] == "carpet", "forward trial")
        events = data["telemetry"]
        mode, dirs = "I", "FF"
    else:
        require(data["schema"] == 183 and data["stopConfirmed"] is True, "TRK183 stop")
        mode, dirs = data["initial"]["mode"], data["initial"]["dirs"]
        events = [(e["ms"], e["data"]) for e in data["events"] if e["kind"] == "status"]
    model, reports, gyro, odom, tel_gaps, moving, angles, raw, bias = convert(
        events, data["boot"], legacy)
    t0 = moving[0]
    if wireless:
        compare_wire(wireless, reports, gyro)

    left, right = [int(reports[-1][k]) - int(reports[0][k]) for k in ("left_count", "right_count")]
    if name == "pi_fixed15_right":
        compare_usb(gyro, left, right)
    if legacy:
        require((left, right) == (reference["encoder"]["left_ct"], reference["encoder"]["right_ct"]),
                "video trial mismatch")
    k = float(model.mm_per_count)
    angle = math.degrees((right - left) * k / (1000 * model.spacing))
    if not legacy:
        require((model.left_count, model.right_count) == (left, right)
                and math.isclose(math.degrees(model.yaw), angle, abs_tol=1e-9), "odom mismatch")
    if reference and not legacy:
        require((left, right) == (int(reference["left_net"]), int(reference["right_net"])),
                "previous count mismatch")
    video = reference["video"] if legacy else {}
    summary = dict(run=name, surface="air" if name == "wifi_air_pivot_12" else "carpet",
                   mode=mode, directions=dirs,
                   pwm_pct=data["initial"]["goal"][0]/10 if mode == "U" else None,
                   esp_boot=data["boot"], session=data["session"],
                   left_ct=left, right_ct=right, left_mm=left*k, right_mm=right*k,
                   mean_track_mm=(left + right)*k/2, x_mm=None if legacy else 1000*model.x,
                   y_mm=None if legacy else 1000*model.y, enc_deg=angle, gyro_deg=angles[-1][1],
                   enc_minus_gyro_deg=angle-angles[-1][1], gyro_raw_deg=raw,
                   bias_mrad_s=bias, video_forward_mm=video.get("forward_mm"),
                   video_left_mm=video.get("lateral_left_mm"),
                   video_deg=video.get("left_turn_deg"), enc_samples=len(reports),
                   gyro_samples=len(gyro), tel_breaks=tel_gaps, wire_checked=bool(wireless),
                   first_pwm_tel_ms=t0, last_pwm_tel_ms=moving[-1],
                   last_enc_ms=reports[-1]["encoder_t_ms"])

    def relative(rows):
        return [[t - t0, *[round(x, 5) for x in values]] for t, *values in rows]

    return dict(summary={k: round(v, 6) if type(v) is float else v for k, v in summary.items()},
                odom=relative(odom), imu=relative(angles))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    runs = [replay(*args) for args in recordings()]
    out.mkdir(parents=True, exist_ok=True)
    with (out / "summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=runs[0]["summary"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(r["summary"] for r in runs)
    template = Path(__file__).with_suffix(".html.in")
    body = json.dumps(runs, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    (out / "compare.html").write_text(template.read_text().replace("__RUNS__", body))


if __name__ == "__main__":
    main()
