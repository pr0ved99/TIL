"""Offline replay of the C-32 download and final STM32 boot. No hardware access."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_current_adc import export as export_current
from export_temperature_adc import export as export_temperature


def check():
    if not __debug__:
        raise RuntimeError("Run without -O for evidence checks")
    raw = (HERE / "raw.bin").read_bytes()
    status = (HERE / "status.jsonl").read_bytes()
    assert sha256(raw).hexdigest() == "5a176976056d4b8276ca83721e8dd960379c33f7632a62a31ae6482a88f13af0"
    assert sha256(status).hexdigest() == "9896aa63b62d76b5803d977fc7f3d4bf70cfaea77fc9c394c4cfb198a182fb0b"
    with gzip.open(HERE / "reads.time.gz", "rt") as stream:
        assert sum(int(line.split()[1]) for line in stream) == len(raw)
    times = (HERE / "rx.time").read_text().splitlines()[1:-1]
    lines = raw.splitlines(keepends=True)
    assert len(lines) == len(times) == 2777
    assert [i for i, line in enumerate(lines, 1) if line.startswith(b"ENC_SELF_TEST,")] == [3, 1061, 1064]
    start = 1064 - 1
    boot_time = times[start].split()[0]
    active = lines[start:]
    assert all(line.endswith(b"\r\n") for line in active)
    assert active[0] == b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n"

    with TemporaryDirectory() as work:
        tmp = Path(work)
        capture = tmp / "boot.bin"
        # Preserve raw.bin line numbers without mixing in the pre-download run.
        capture.write_bytes(b"\n" * start + b"".join(active))
        current = export_current(capture, tmp / "current.csv", {})
        temp = export_temperature(capture, tmp / "temperature.csv", {})
        assert len(current) == 414 and current[0]["seq"] == 1
        assert len(temp) == 41 and all(r["observed_blocks"] == 10 for r in temp)
        for i, r in enumerate(temp, 1):
            assert r["seq"] == 10 * i and r["board_ms"] == 1000 * i + 36
            assert r["source_line"] == current[i * 10 - 1]["source_line"] + 1
            assert r["pc2_ntc_status"] == r["pc3_ntc_status"] == "raw_only"
        for name in ("current.csv", "temperature.csv"):
            out = HERE / name
            data = (tmp / name).read_bytes()
            if not out.exists():
                with out.open("xb") as dst:
                    dst.write(data)
            assert data == out.read_bytes(), name
    for rows, col in [(temp, "pc2_counts"), (temp, "pc3_counts"),
                      (current, "pc0_pin_v"), (current, "pc1_pin_v"), (current, "vdda_v")]:
        values = [float(row[col]) for row in rows]
        print(col, len(rows), "min / mean / max", min(values), round(mean(values), 6), max(values))

    enc = [line for line in active if line.startswith(b"ENC,")]
    diag = [line for line in active if line.startswith(b"SENSOR_LINK,")]
    gyro = [line for line in active if line.startswith(b"IMU_GYRO,")]
    assert len(active) == 1 + len(current) + len(temp) + len(enc) + len(diag) + len(gyro)
    assert len(enc) == len(diag) == 413 and len(gyro) == 432
    for i, line in enumerate(enc, 1):
        assert line == f"ENC,seq={i},t_ms={100*i+54},tim3=32768,tim5=2147483648\r\n".encode()
    assert all(re.fullmatch(rb"SENSOR_LINK,poll_max_ms=1,enc_max_ms=5,gyro_n=\d+,imu=OK,usb_err=0\r\n", s)
               for s in diag)
    ids = [int(re.fullmatch(rb"IMU_GYRO,rx_ms=\d+,seq=(\d+),x_mrad_s=-?\d+,y_mrad_s=-?\d+,"
                            rb"z_mrad_s=-?\d+\r\n", s)[1]) for s in gyro]
    gaps = [(a, b) for a, b in zip(ids, ids[1:]) if (b-a) % 256 != 1]
    assert gaps == [(47, 49)]
    print("ENC", len(enc), "unchanged, diagnostics", len(diag), "gyro", len(gyro), "seq gaps", gaps)

    snapshots = [json.loads(line) for line in status.splitlines()]
    post = [s for s in snapshots if s["local_time"] >= boot_time]
    assert len(post) == 286 and post[0]["stm_stale"] and post[0]["k1"] is None
    blocks = {(row["seq"], row["board_ms"]) for row in current}
    observed = post[1:]
    for s in observed:
        k = s["k1"]
        assert s["stm_connected"] and not s["stm_stale"] and k["valid"]
        assert (s["startup_state"], s["state"], s["reason"]) == ("READY", "FAULT", "ESTOP_ACTIVE")
        assert (k["seq"], k["ms"]) in blocks
        assert k["state"] == ("PENDING" if k["seq"] == 1 else "BOTH_LOW")
        assert all(s[key] == 0 for key in ("left_pwm", "right_pwm", "left_cps", "right_cps", "err", "drop"))
    assert len({s["k1"]["seq"] for s in observed}) == 284
    print("K1", len(observed), "matches, 1 stale reply excluded, final USB boot starts at", boot_time)


if __name__ == "__main__":
    check()
