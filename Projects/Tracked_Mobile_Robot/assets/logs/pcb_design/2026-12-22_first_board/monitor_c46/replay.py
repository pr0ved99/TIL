"""Recheck only what the STM32 USB stream and read-only ESP status can establish."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT/"04_PC_Serial_Control/tools"), str(ROOT/"03_Firmware/tests")]
from monitor_c46 import replay
from export_sensor_link import measurements, diagnostics
from imu_c45.audit import inspect


def verify():
    for line in (HERE/"SHA256SUMS").read_text().splitlines():
        sha, path = line.split()
        assert hashlib.sha256((HERE/path).read_bytes()).hexdigest() == sha
    raw = (HERE/"raw.bin").read_bytes()
    with gzip.open(HERE/"reads.time.gz", "rt") as reads:
        assert sum(int(l.split()[1]) for l in reads) == len(raw)
    diag = inspect(raw)
    print("IMU", diag)
    assert diag["failures"] == [] and len(diag["attempts"]) == 1
    lines = raw.splitlines(keepends=True)
    usb = measurements(lines)
    errs = diagnostics(lines)
    assert all(not r["lost"] for r in errs)
    print("link snapshots", len(errs), "err", sorted(set(r["err"] for r in errs)))
    enc = re.findall(rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", raw, re.M)
    assert len(enc) == raw.count(b"ENC,") and enc
    assert all(int(e[0]) == i and e[2:] == (b"32768", b"2147483648") for i,e in enumerate(enc,1))
    print("ENC unchanged", len(enc))
    volt = {r["board_ms"]:r for r in usb}
    gyr = {int(g[0]):tuple(map(int,g[1:])) for g in re.findall(
        rb"^IMU_GYRO,rx_ms=(\d+),seq=(\d+),x_mrad_s=(-?\d+),y_mrad_s=(-?\d+),z_mrad_s=(-?\d+)\r$",raw,re.M)}
    esp = [json.loads(l) for l in (HERE/"status.jsonl").read_text().splitlines()]
    assert len({r["boot_id"] for r in esp}) == 1
    for r in esp:
        assert r["startup_state"] == "READY" and r["stm_connected"] and not r["stm_stale"]
        assert r["reason"] == "ESTOP_ACTIVE" and r["pair41"]["drive"] is False
        assert r["encoder_valid"] and r["left_count"] == r["right_count"] == "0"
        assert not any(r[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps", "drop"))
        k = r["k1"]
        assert k["valid"] and k["state"] == "BOTH_LOW"
        assert all(k[n] == volt[k["ms"]][n] for n in ("seq", "j7_uv", "j8_uv", "state", "reason"))
        g = r["gyro"]
        if g is not None:
            assert gyr[g["rx_ms"]] == tuple(g[n] for n in ("seq", "x_mrad_s", "y_mrad_s", "z_mrad_s"))
    print("HTTP", len(esp), Counter(r["pair41"]["state"] for r in esp),
          "gyro",sum(r["gyro"] is not None for r in esp))
    print("last_seq changes",[(r["local_time"],r["last_seq"]) for i,r in enumerate(esp)
                              if i == 0 or r["last_seq"] != esp[i-1]["last_seq"]][:20])
    rows, audit = replay(HERE, True)
    assert not audit.issues and len(rows) == len(usb)
    assert len(audit.gyro_records) == len(gyr) == 1704
    assert all("gyro_ms" not in r for r in rows[:3])
    assert all(0 <= r["ms"] - r["gyro_ms"] == r["gyro_age_ms"] <= 100 for r in rows[3:])
    latest, newer = 0, []
    for line in lines:
        if line.startswith(b"IMU_GYRO,rx_ms="):
            latest = int(line.split(b",")[1].split(b"=")[1])
        if line.startswith(b"K1,"):
            delta = latest - int(line.split(b",")[2].split(b"=")[1])
            if delta > 0:
                newer.append(delta)
    assert (len(newer), min(newer), max(newer)) == (107, 1, 16)
    aligned = {r["gyro_ms"] for r in rows if "gyro_ms" in r}
    assert set(gyr)-aligned == {96659}
    print("joined",len(rows),Counter(r["k1"] for r in rows))
    print("raw gyros",len(gyr),"distinct aligned",len(aligned),"future reports",len(newer))
    for k in ("j7_v","j8_v","j3_v","j4_v","j5_c","j6_c","gyro_ms","tel_ms","j3_delta_a","j4_delta_a"):
        numbers = [r[k] for r in rows if k in r]
        print(k,len(numbers),min(numbers),max(numbers))
    print("reference",next((r["zero3_v"],r["zero4_v"]) for r in rows if "zero3_v" in r))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    verify()
