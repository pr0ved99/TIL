"""Compare saved DV1 wheel and gyro clocks without opening any hardware or ROS graph."""
import argparse
import csv
from datetime import datetime, timedelta
import json
import math
from pathlib import Path
from statistics import median
from zipfile import ZipFile

from compare_motion import LOG, TRK, WheelOdometry, gyro_trace, messages, read, require
from live_odom import ENC, GYRO, decode, increments
from monitor_c46 import track183
from wifi183 import crc, decode_page, telemetry
from wifi_motion import Motion, pc_time_ns
from wifi_samples import Decision, Sample, Stream, U32

DV1 = LOG / "2026-12-31_common_drive"


def cases():
    """Only sessions with physical output. Exclude zero handback and no-start trials."""
    for name in ("straight_video", "pivot_video"):
        for path in sorted((TRK / name).glob("trial-*.json")):
            trial = read(path)
            label = "straight" if name == "straight_video" else "pivot_" + str(trial["base"])
            yield label, path.parent, "wifi/", trial
    for folder, prefix in (
        *((f"browser_pi_0{i}", "") for i in range(3, 6)),
        ("ros2_handoff", "drive/"), ("ros2_handoff_02", "drive/"),
        ("ros2_handoff_03", "drive/"), ("ros2_handoff_03", "end/"),
        *((f"ros2_turn_0{i}", "drive/") for i in range(3, 10)),
    ):
        path = DV1 / folder
        with ZipFile(path / "capture.zip") as z:
            trials = [json.loads(z.read(n)) for n in z.namelist()
                      if n.startswith(prefix + "trial-") and n.endswith(".json")]
        trial, = [t for t in trials if t["stm_result"]["gd_on"]]
        yield folder + ("_end" if prefix == "end/" else ""), path, prefix, trial


def pc_ms(stamp):
    dt = datetime.fromisoformat(stamp)
    require(dt.tzinfo is not None, "timestamp needs timezone")
    return round(dt.timestamp() * 1000)


def usb(z, prefix, result, lo, hi):
    """Tie the raw counter and IMU lines to the USB boot containing this TRK183 row."""
    lines = z.read(prefix + "raw.bin").split(b"\n")[:-1]
    times = z.read(prefix + "rx.time").decode().splitlines()[1:-1]
    require(len(lines) == len(times), "USB timestamps")
    key = f'TRK183,base={result["gd_base"]},'.encode()
    index, = [i for i, line in enumerate(lines) if line.startswith(key)]
    require(track183(lines[index] + b"\n") == result, "USB result mismatch")
    resets = [i for i, line in enumerate(lines) if b"ENC_SELF_TEST" in line]
    first = max((i for i in resets if i < index), default=0)
    last = min((i for i in resets if i > index), default=len(lines))
    enc, gyro = [], []
    for i in range(first, last):
        line = lines[i] + b"\n"
        if m := GYRO.fullmatch(line):
            ms, seq, *rates = map(int, m.groups())
            sample = Sample(ms, seq, tuple(rates))
            dest = gyro
        elif ENC.fullmatch(line):
            sample, dest = decode(line), enc
        else:
            continue
        if lo <= sample.ms <= hi:
            stamp, idx = times[i].split()
            require(int(idx) == i + 1, "USB row index")
            dest.append((sample, pc_ms(stamp)))
    return enc, gyro


def radio(z, prefix, trial, lo, hi):
    """Read raw W183 events. K1 gap flags are independent of IMU and TEL sequence."""
    esp, stm, base = (trial[k] for k in ("esp_boot", "stm_boot", "base"))
    records = {}
    with z.open(prefix + "wire.jsonl") as source:
        for row in map(json.loads, source):
            if not row.get("body", "").startswith(f"W183,1,{esp},"):
                continue
            _, _, _, page = decode_page(row["body"])
            at = pc_ms(row["at"])
            for idx, rx, line in page:
                old = records.setdefault(idx, (rx, line, at))
                require(old[:2] == (rx, line), "changed W183 event")
    tel, gyro, ids, results = [], [], [], []
    for idx, (_, line, at) in records.items():
        if line.startswith("T,"):
            tag, t = telemetry(line.split(",")[1:])
            if lo <= t["ms"] <= hi:
                require(tag == stm and t["encoder_valid"] and "left_count" in t, "wrong boot/encoder")
                require(t["err"] == t["drop"] == 0, "TEL errors")
                tel.append(t)
                ids.append(idx)
        elif line.startswith("IMU_GYRO,"):
            m = GYRO.fullmatch((line + "\n").encode())
            require(m, "wire gyro format")
            ms, seq, *rates = map(int, m.groups())
            if lo <= ms <= hi:
                gyro.append((Sample(ms, seq, tuple(rates)), at))
                ids.append(idx)
        elif line.startswith(f"R183,{stm},TRK183,base={base},"):
            body, check = line.rsplit(",", 1)
            require(crc(body) == check, "wire result CRC")
            results.append(track183((body.split(",", 2)[2] + "\r\n").encode()))
            ids.append(idx)
    require(results == [trial["stm_result"]], "wire result mismatch")
    first, last = min(ids), max(ids)
    require(all(i in records for i in range(first, last + 1)), "W183 gap")
    require(all(not line.startswith("X,") or line == "X,gap"
                for i, (_, line, _) in records.items() if first <= i <= last), "W183 damage")
    return tel, gyro


def continuous(samples, modulus, lo, hi):
    require(samples and 0 <= samples[0].ms-lo <= 150 and 0 <= hi-samples[-1].ms <= 150,
            "incomplete window")
    for a, b in zip(samples, samples[1:]):
        require((b.seq-a.seq) % modulus == 1 and 0 < b.ms-a.ms <= 150, "sample discontinuity")


def compare_gyro(source, wireless):
    """Count gaps explicitly. Never interpolate, or use USB to complete a Wi-Fi integral."""
    actual = {s.ms: s for s in source}
    require(all(actual.get(s.ms) == s for s in wireless), "gyro mismatch")
    received = {s.ms for s in wireless}
    require([s for s in source if s.ms in received] == wireless, "gyro order")
    return [s for s in source if s.ms not in received]


def steps(ticks):
    return [b-a for a, b in zip(ticks, ticks[1:])]


def replay_stm(tel, imu, on):
    """Generate Jazzy messages with source stamps and the project's real geometry."""
    wheels = [Sample(t["encoder_ms"], t["tel_count"],
                     (int(t["left_count"]), int(t["right_count"]))) for t in tel]
    baseline = [w.values for w in wheels if w.ms <= on-150]
    require(len(baseline) >= 3 and len(set(baseline)) == 1, "moving baseline")
    require(wheels[-1].values == wheels[-2].values and
            all(not any(t[k] for k in ("left_cps", "right_cps", "left_pwm_permille",
                                       "right_pwm_permille")) for t in tel[-2:]), "moving tail")
    require(any(t["left_pwm_permille"] or t["right_pwm_permille"] for t in tel), "no output")
    model = WheelOdometry()
    angles, rates = [(wheels[0].ms, 0.0)], []
    for name, stream, series in (("wheel", Stream(U32), wheels), ("gyro", Stream(256), imu)):
        for i, s in enumerate(series):
            decision = stream.observe(s)
            require(decision.reason == ("baseline" if not i else "publish"), "unexpected stream gap")
            if not i and name == "wheel":
                continue
            topic, packet = next(messages(model, name, decision, s.ms * 1_000_000))
            stamp = packet.header.stamp
            require(stamp.sec * 10**9 + stamp.nanosec == s.ms * 10**6, "stamp mismatch")
            if name == "wheel":
                require(topic == "/wheel/odom" and packet.child_frame_id == "base_footprint", "odom")
                angles.append((s.ms, math.degrees(model.yaw)))
            else:
                require(topic == "/imu/data" and packet.header.frame_id == "imu_link", "IMU")
                rates.append((s.ms, packet.angular_velocity.z))
    trace, raw, bias = gyro_trace(rates, on)
    return model, angles, trace, raw, bias


def check_socket(z, prefix, trial):
    """Replay only the frames actually logged by the operator, at recorded elapsed ms."""
    rows = list(map(json.loads, z.open(prefix + "turn.jsonl")))
    start = datetime.fromisoformat(rows[0]["pressed"])
    frames = [(r["ms"], r["received"]) for r in rows if r.get("received", {}).get("source") == "STM_UART"]
    require(frames, "no control status")
    motion = Motion()
    for n, (elapsed, s) in enumerate(frames, 1):
        require((s["boot_id"], s["pair41"]["stm"]) == (trial["esp_boot"], trial["stm_boot"]),
                "socket boot")
        row = dict(pc_time=(start + timedelta(milliseconds=elapsed)).isoformat(),
                   elapsed_ms=elapsed, status=s)
        try:
            motion.process(row, pc_time_ns(row))
        except ValueError as exc:
            return str(exc), frames, n
    return "continuous", frames, len(frames)


def video(folder, base):
    if folder.name == "straight_video":
        return read(folder / "measurements.json")["video"]["body"]["final_mm"], None, None
    if folder.name == "pivot_video":
        with (folder / "summary.csv").open(encoding="utf-8-sig") as f:
            row, = [r for r in csv.DictReader(f) if int(r["base"]) == base]
        return None, float(row["video_deg"]), float(row["shift_mm"])
    return None, None, None


def replay(name, folder, prefix, trial):
    r = trial["stm_result"]
    on, off = r["gd_on"], r["gd_off"]
    require(0 < on < off and trial["base"] == r["gd_base"], "wrong result")
    lo, hi = on - 800, off + 900
    ros = name.startswith("ros2_turn_")
    with ZipFile(folder / "capture.zip") as z:
        enc, gyro = usb(z, "usb/" if prefix == "wifi/" else prefix, r, lo, hi)
        tel, wifi = radio(z, prefix, trial, lo, hi)
        status, frames, checked = check_socket(z, prefix, trial) if ros else (None, [], None)
    source = [s for s, _ in gyro]
    continuous(source, 256, lo, hi)
    continuous([s for s, _ in enc], U32, lo, hi)
    continuous([Sample(t["ms"], t["tel_count"], ()) for t in tel], U32, lo, hi)
    missing = compare_gyro(source, [s for s, _ in wifi])
    model, odom, imu, raw, bias = replay_stm(tel, source, on)
    # Vary only the time intervals. Keep the same samples and pre-run gyro bias.
    require(min(steps([at for _, at in gyro])) > 0, "PC clock rollback")
    receipt_deg = math.degrees(sum(
        (b.values[2] + a.values[2] - 2*bias) * (tb-ta) / 2_000_000
        for (a, ta), (b, tb) in zip(gyro, gyro[1:])))
    # The USB timer snapshots have their own phase. Integrate on that grid too.
    usb_model = WheelOdometry()
    for i, ((a, _), (b, _)) in enumerate(zip(enc, enc[1:]), 1):
        delta = increments(a, b)
        if i == 1 or i == len(enc) - 1:
            require(delta[:2] == (0, 0), "USB endpoints moving")
        d = Decision("publish", increment=delta)
        next(messages(usb_model, "wheel", d, b.ms * 1_000_000))
    require((model.left_count, model.right_count) ==
            (usb_model.left_count, usb_model.right_count), "USB/TEL displacement")
    xy_gap = 1000 * math.hypot(model.x - usb_model.x, model.y - usb_model.y)
    w = [t for t, _ in odom]
    g = [s.ms for s in source]
    # Nearest-sample separation within motion, independent of UART or PC arrival.
    near = [min(abs(t-u) for u in g) for t in w if on <= t <= off]
    page = {s: at for s, at in wifi}
    arrival = [page[s]-at for s, at in gyro if s in page]
    offsets = [at-s.ms for s, at in enc + gyro]
    paired = [abs(x["encoder_t_ms"] - x["gyro"]["rx_ms"]) for _, x in frames if x["gyro"]]
    vdist, vdeg, vshift = video(folder, trial["base"])
    summary = dict(
        run=name, source=folder.name, path=prefix, esp=trial["esp_boot"], stm=trial["stm_boot"],
        base=trial["base"], reason=r["gd_reason"], on_ms=on, off_ms=off, duration_ms=off-on,
        left_ct=model.left_count, right_ct=model.right_count,
        left_mm=model.left_count*model.metres_per_count*1000,
        right_mm=model.right_count*model.metres_per_count*1000,
        forward_mm=model.centre_distance*1000, x_mm=model.x*1000, y_mm=model.y*1000,
        wheel_deg=odom[-1][1], gyro_usb_deg=imu[-1][1], gyro_raw_deg=raw, bias_mrad_s=bias,
        gyro_wifi_deg=None if missing else imu[-1][1], diff_deg=odom[-1][1]-imu[-1][1],
        gyro_usb_pc_deg=receipt_deg, usb_wheel_xy_gap_mm=xy_gap,
        video_forward_mm=vdist, video_deg=vdeg, video_shift_mm=vshift,
        wheel_n=len(w), wheel_min_ms=min(steps(w)), wheel_max_ms=max(steps(w)),
        tel_max_age_ms=max(t["ms"]-t["encoder_ms"] for t in tel),
        gyro_n=len(g), gyro_min_ms=min(steps(g)), gyro_max_ms=max(steps(g)),
        nearest_max_ms=max(near), usb_enc_n=len(enc),
        usb_rx_spread_ms=max(offsets)-min(offsets), wifi_gyro_n=len(wifi),
        wifi_seq_missing=" ".join(str(s.seq) for s in missing),
        wifi_gyro_max_ms=max(steps([s.ms for s, _ in wifi]), default=None),
        page_minus_usb_med_ms=median(arrival) if arrival else None,
        page_minus_usb_max_ms=max(arrival, default=None),
        socket=status, socket_frames=len(frames), socket_checked=checked, socket_max_sep_ms=max(paired, default=None),
        socket_last_tel_rel_off_ms=frames[-1][1]["stm_t_ms"]-off if frames else None)
    return dict(summary={k: round(v, 6) if type(v) is float else v for k, v in summary.items()},
                wheel=[[ms-on, round(deg, 5)] for ms, deg in odom],
                gyro=[[ms-on, round(deg, 5), int(s in page), s.seq] for (ms, deg), s in zip(imu, source)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    out = parser.parse_args().out
    runs = [replay(*args) for args in cases()]
    out.mkdir(parents=True, exist_ok=True)
    with (out / "summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=runs[0]["summary"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(r["summary"] for r in runs)
    template = Path(__file__).with_suffix(".html.in").read_text()
    data = json.dumps(runs, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    (out / "compare.html").write_text(template.replace("__RUNS__", data))


if __name__ == "__main__":
    main()
