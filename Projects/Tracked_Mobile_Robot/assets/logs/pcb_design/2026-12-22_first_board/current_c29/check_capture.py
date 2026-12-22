"""Replay the 2026-12-23 C-29 capture only. No serial or network access."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_current_adc import export


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable evidence checks")
    usb = HERE / "raw.bin"
    raw = usb.read_bytes()
    assert sha256(raw).hexdigest() == "cc9196ead5811c344270a38dc8b542e5e904c6f1738af02cf57603394927bc29"
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "current.csv"
        rows = export(usb, output, {})
        assert output.read_bytes() == (HERE / "current.csv").read_bytes()
    assert (len(rows), rows[0]["seq"], rows[-1]["seq"]) == (709, 1, 709)
    blocks = {r["seq"]: r["board_ms"] for r in rows}
    print("CURRENT_ADC", len(rows), "blocks, ms", blocks[1], "..", blocks[709])
    for key in ("pc0_pin_v", "pc1_pin_v", "vdda_v"):
        print(key, round(mean(float(r[key]) for r in rows), 6))

    # The capture includes the previous firmware and the download resets.
    lines = raw.splitlines()
    times = (HERE / "rx.time").read_text().splitlines()[1:-1]
    assert len(times) == len(lines)
    assert sum(int(s.split()[1]) for s in (HERE / "reads.time").read_text().splitlines()) == len(raw)
    start = max(i for i, line in enumerate(lines) if line.startswith(b"ENC_SELF_TEST,"))
    assert start < rows[0]["source_line"] - 1
    active = lines[start:]
    enc = [line for line in active if line.startswith(b"ENC,")]
    diag = [line for line in active if line.startswith(b"SENSOR_LINK,")]
    assert len(enc) == len(diag) == 710 and len(active) == 1 + 710 * 2 + len(rows)
    for i, line in enumerate(enc, 1):
        assert line == f"ENC,seq={i},t_ms={432+100*i},tim3=32768,tim5=2147483648".encode()
    pattern = rb"SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+),gyro_n=0,imu=reset_tx_fail,usb_err=0"
    matches = [re.fullmatch(pattern, line) for line in diag]
    assert all(matches)
    peaks = [max(int(m[i]) for m in matches) for i in (1, 2)]
    assert max(peaks) <= 20
    print("USB C-29 boot line", start + 1, "ENC", len(enc), "max ms", peaks, "IMU reset_tx_fail")

    data = (HERE / "status.jsonl").read_bytes()
    assert sha256(data).hexdigest() == "9214ae76a4d2dfcf89e1fc8c487223924298a2e8b3072a04c04de185a74a9aee"
    boot_time = times[start].split()[0]
    snapshots = [json.loads(line) for line in data.splitlines()[1:]]
    observed = [s for s in snapshots if s["local_time"] >= boot_time and s["k1"]]
    for s in observed:
        k = s["k1"]
        assert s["stm_connected"] and not s["stm_stale"] and k["valid"]
        assert (s["startup_state"], s["state"], s["reason"]) == ("READY", "FAULT", "ESTOP_ACTIVE")
        assert all(s[key] == 0 for key in ("left_pwm", "right_pwm", "left_cps", "right_cps", "err", "drop"))
        assert blocks[k["seq"]] == k["ms"]
        assert k["state"] == ("PENDING" if k["seq"] == 1 else "BOTH_LOW")
    unique = {s["k1"]["seq"] for s in observed}
    assert len(observed) == 621 and len(unique) == 612
    stamps = [datetime.fromisoformat(s["local_time"]) for s in observed]
    gap = max((b - a).total_seconds() for a, b in zip(stamps, stamps[1:]))
    print("K1 responses", len(observed), "distinct", len(unique), "max gap s", gap)
    print("ESP boot IDs", list(dict.fromkeys(s["boot_id"] for s in observed)))
    for key in ("j7_uv", "j8_uv"):
        print(key, round(mean(s["k1"][key] for s in observed), 2))


if __name__ == "__main__":
    main()
