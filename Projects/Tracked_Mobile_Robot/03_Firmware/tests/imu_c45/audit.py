"""Read-only comparison of old captures or a single C-45 USB startup."""
import argparse
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2] / "assets/logs/pcb_design/2026-12-22_first_board"
OLD = ("adc_k1_link_210735.bin", "k1_c26_232039.bin", "current_c29/raw.bin", "air_link_c44/raw.bin")
START = re.compile(rb"IMU_START,v=45,try=([12]),ms=(\d+),result=(\w+),int_ms=(\d+),"
                   rb"io=(\d+),err=([0-9A-F]+),busy=([01]),rst=([01]),int=([01]),scl=([01]),sda=([01])")
GYRO = re.compile(rb"IMU_GYRO,rx_ms=(\d+),seq=(\d+),x_mrad_s=-?\d+,y_mrad_s=-?\d+,z_mrad_s=-?\d+")
LINK = re.compile(rb"SENSOR_LINK,poll_max_ms=\d+,enc_max_ms=\d+,gyro_n=(\d+),imu=(\w+),usb_err=(\d+)")


def history():
    marker = b"IMU_GYRO,ERROR,reset_tx_fail"
    for name in OLD:
        raw = (BASE / name).read_bytes()
        if raw.count(marker) != 1:
            raise ValueError(name)
        before, after = raw.split(marker)
        yield dict(file=name, sha256=hashlib.sha256(raw).hexdigest(),
                   line=before.count(b"\n")+1, previous_ok=before.count(b",imu=OK,"),
                   latched=after.count(b",gyro_n=0,imu=reset_tx_fail,usb_err=0"),
                   gyro_after=after.count(b"IMU_GYRO,rx_ms="))


def inspect(raw):
    """Use one boot only. First/last partial USB lines can be outside the capture."""
    rows = raw.split(b"\n")[:-1]
    attempts, gyro, link, failures = {}, [], [], []
    for i, line in enumerate(rows):
        line = line.rstrip(b"\r")
        if line.startswith(b"IMU_START,"):
            m = START.fullmatch(line)
            if not m:
                failures.append("bad startup row")
                continue
            data = dict(zip(("try", "ms", "result", "int_ms", "io", "err", "busy", "rst",
                             "int", "scl", "sda"), (v.decode() for v in m.groups())))
            old = attempts.setdefault(data["try"], data)
            if old != data:
                failures.append("conflicting startup records")
        elif line.startswith(b"IMU_GYRO,rx_ms="):
            m = GYRO.fullmatch(line)
            if not m:
                failures.append("bad gyro row")
                continue
            gyro.append(tuple(map(int, m.groups())))
        elif line.startswith(b"SENSOR_LINK,"):
            m = LINK.fullmatch(line)
            if not m:
                failures.append("bad link row")
                continue
            link.append((int(m[1]), m[2].decode(), int(m[3])))
        elif line.startswith((b"IMU_GYRO,ERROR", b"IMU_GYRO,TX_FAIL")):
            failures.append(f"gyro fault at row {i+1}")
    if list(attempts) not in (["1"], ["1", "2"]):
        failures.append("missing or unordered attempt")
    if attempts:
        last = list(attempts.values())[-1]
        if (last["result"] != "set_tx_ok" or not 90 <= int(last["int_ms"]) <= 500 or
                any(last[k] != "0" for k in ("io", "err", "busy")) or last["rst"] != "1"):
            failures.append("startup incomplete")
        if "2" in attempts and attempts.get("1", {}).get("result") == "set_tx_ok":
            failures.append("unexpected second attempt")
    if len(link) < 100 or not link or link[-1][1] != "OK":
        failures.append("need 100 link records and final OK")
    ready = False
    prev = 0
    for count, status, err in link:
        if (count < prev or err or status not in ("WAIT", "OK") or
                (ready and status != "OK") or (status == "OK") != (count > 0)):
            failures.append("link fault, restart or loss")
            break
        ready |= status == "OK"
        prev = count
    elapsed = [((b[0]-a[0]) & 0xffffffff) for a, b in zip(gyro, gyro[1:])]
    gaps = sum(b[1] != (a[1]+1) % 256 for a, b in zip(gyro, gyro[1:]))
    if len(gyro) < 100 or gaps or max(elapsed, default=0) >= 1000 or not any(elapsed):
        failures.append("insufficient or discontinuous gyro")
    return dict(attempts=list(attempts.values()), gyro=len(gyro), statuses=len(link), seq_gaps=gaps,
                max_gap_ms=max(elapsed, default=0), failures=list(dict.fromkeys(failures)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", help="one boot including the 3 s diagnostic replay")
    args = parser.parse_args()
    if args.file:
        report = inspect(args.file.read_bytes())
        print(json.dumps(report, indent=2))
        raise SystemExit(bool(report["failures"]))
    print(json.dumps(list(history()), indent=2))
