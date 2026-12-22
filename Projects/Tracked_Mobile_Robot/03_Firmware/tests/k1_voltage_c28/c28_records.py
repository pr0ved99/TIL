"""Read existing C-26/27/28 binary and HTTP evidence. No live connections."""
from collections import Counter
from itertools import groupby
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[3]/"assets/logs/pcb_design/2026-12-22_first_board"
DIR = DATA/"k1_c28"
FORMATS = {
    "enc": re.compile(rb"ENC,seq=(\d+),t_ms=\d+,tim3=\d+,tim5=\d+"),
    "diag": re.compile(rb"SENSOR_LINK,poll_max_ms=\d+,enc_max_ms=\d+,gyro_n=\d+,imu=(?:OK|WAIT),usb_err=\d+"),
    "gyro": re.compile(rb"IMU_GYRO,rx_ms=\d+,seq=\d+,x_mrad_s=-?\d+,y_mrad_s=-?\d+,z_mrad_s=-?\d+"),
}


def audit(raw):
    # Work in bytes. Keep late-open and incomplete final fragments separate.
    parts = raw.split(b"\r\n")
    tail = parts.pop()
    startup = parts[:3] == [b"IMU_PKT,len=276,ch=0,seq=0,data0=00",
                            b"IMU_GYRO,TX_OK", b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS"]
    skip = 3 if startup else int(not any(p.fullmatch(parts[0]) for p in FORMATS.values()))
    counts, excluded, sequences = Counter(), [], []
    for n, line in enumerate(parts[skip:], skip+1):
        for kind, pattern in FORMATS.items():
            if match := pattern.fullmatch(line):
                counts[kind] += 1
                if kind == "enc":
                    sequences.append(int(match[1]))
                break
        else:
            excluded.append(n)
    assert sequences == list(range(sequences[0], sequences[-1]+1))
    return counts, excluded, (0 if startup else skip, len(tail))


def load(name):
    if name == "26":
        binary, status = DATA/"k1_c26_232459.bin", DATA/"k1_c26_mounted.jsonl"
    elif name == "27":
        binary, status = DATA/"k1_c27_233813.bin", DATA/"k1_c27_status.jsonl"
    else:
        binary, status = DIR/f"{name}.bin", DIR/f"{name}.jsonl"
    page, *rows = map(json.loads, status.read_text().splitlines())
    assert page["page_sha256"] == "e6525d781c0b59f916c7c4fda86a23a921f2003c296a661f28d27ac3daf48dcc"
    return binary.read_bytes(), rows


if __name__ == "__main__":
    for name in ("26", "27", "a", "b", "c", "d"):
        raw, rows = load(name)
        print(name, audit(raw))
        for boot, batch in groupby(rows, key=lambda r:r["boot_id"]):
            group = list(batch)
            print(boot, len(group), "first stm_t_ms minus uptime_ms",
                  group[0]["stm_t_ms"]-group[0]["uptime_ms"],
                  Counter((r["startup_state"], r["err"], r["drop"]) for r in group))
