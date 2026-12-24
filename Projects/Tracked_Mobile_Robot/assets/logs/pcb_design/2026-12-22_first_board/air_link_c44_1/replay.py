"""C-44.1 post-run USB/HTTP cross-check. No vehicle or network access."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_sensor_link import export


def verify_capture():
    for line in (HERE / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        assert sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    page = json.loads((HERE / "page.json").read_text())
    build = json.loads((HERE / "build.json").read_text())
    assert page["matches_bin"] and page["size"] == build["esp_page"]["bytes"]
    assert page["sha256"] == build["esp_page"]["sha256"]
    data = (HERE / "raw.bin").read_bytes()
    with gzip.open(HERE / "reads.time.gz", "rt") as reads:
        assert sum(int(row.split()[1]) for row in reads) == len(data)
    stamps = (HERE / "rx.time").read_text().splitlines()
    assert stamps[0].startswith("opened ") and stamps[-1].startswith("closed ")
    assert [int(row.split()[1]) for row in stamps[1:-1]] == list(range(1, data.count(b"\n") + 1))
    # ST-LINK was opened after the run. Keep the prefix in raw.bin, don't infer a boot or zero.
    offset = data.index(b"IMU_GYRO,rx_ms=")
    assert offset == 1040 and not data[:offset].isascii()
    usable = data[offset:]
    assert usable.isascii() and usable.endswith(b"\r\n")
    print(stamps[0], stamps[-1], "excluded prefix bytes", offset)
    return page, usable


def usb(data):
    enc = re.findall(rb"^ENC,seq=(\d+),t_ms=\d+,tim3=32768,tim5=2147483648\r$", data, re.M)
    assert len(enc) == data.count(b"ENC,") == 995
    assert list(map(int, enc)) == list(range(1037, 2032))
    assert data.count(b"SENSOR_LINK,") == data.count(b"imu=OK,usb_err=0\r\n") == 995
    pattern = (rb"^IMU_GYRO,rx_ms=(\d+),seq=(\d+),x_mrad_s=(-?\d+),"
               rb"y_mrad_s=(-?\d+),z_mrad_s=(-?\d+)\r$")
    gyro = [tuple(map(int, m)) for m in re.findall(pattern, data, re.M)]
    assert len(gyro) == data.count(b"IMU_GYRO,") == 995
    assert all(b[0] > a[0] and (b[1]-a[1]) % 256 == 1 for a, b in zip(gyro, gyro[1:]))
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"samples.bin"
        path.write_bytes(data)
        adc = export(path, path.with_name("sensors.csv"))
        diag = export(path, path.with_name("uart.csv"), diag=True)
        for name in ("sensors.csv", "uart.csv"):
            assert path.with_name(name).read_text() == (HERE / name).read_text()
    assert len(diag) == 100 and all(not d["err"] and not d["lost"] for d in diag)
    assert [a["seq"] for a in adc] == list(range(1037, 2034))
    assert all(a["state"] == "BOTH_LOW" for a in adc)
    assert [a["observed_blocks"] for a in adc if a["observed_blocks"]] == [4] + [10] * 99
    print("stationary ENC", len(enc), "gyro", len(gyro), "K1", len(adc), "LINK_ERR", len(diag))
    for key in ("j7_uv", "j8_uv", "pc0_pin_v", "pc1_pin_v", "pc2_bench_c", "pc3_bench_c"):
        vals = [float(a[key]) for a in adc if a[key] != ""]
        print(key, len(vals), min(vals), max(vals))
    return {a["seq"]: a for a in adc}, {g[0]: g[1:] for g in gyro}


def web(page, adc, gyro):
    rows = list(map(json.loads, (HERE / "status.jsonl").read_text().splitlines()))
    assert len(rows) == 659 and not (HERE / "wifi.log").read_bytes()
    assert len({r["last_seq"] for r in rows}) == 1
    assert len({r["pair41"]["stm"] for r in rows}) == 1
    for i, r in enumerate(rows):
        assert r["boot_id"] == page["boot_id"] and r["startup_state"] == "READY"
        assert r["stm_connected"] and not r["stm_stale"] and r["stm_age_ms"] < 250
        p, k, g = r["pair41"], r["k1"], r["gyro"]
        assert p["drive"] is False and p["mode"] == "SENSOR" and p["state"] == "MATCH"
        assert r["state"] == "FAULT" and r["reason"] == "ESTOP_ACTIVE"
        assert r["encoder_valid"] and not r["encoder_arm_valid"]
        assert r["left_count"] == r["right_count"] == "0"
        assert all(r[key] == 0 for key in ("left_pwm", "right_pwm", "left_cps", "right_cps",
                                           "vx_mmps", "w_mradps", "err", "drop"))
        assert k["valid"] and k["state"] == "BOTH_LOW" and k["age_ms"] < 300
        assert max(k["j7_uv"], k["j8_uv"]) <= 60000
        if i == 0:
            # The first HTTP response predates both complete USB series.
            assert k["seq"] < min(adc) and g["rx_ms"] < min(gyro)
            continue
        a = adc[k["seq"]]
        assert a["board_ms"] == k["ms"]
        assert all(a[key] == k[key] for key in ("j7_uv", "j8_uv", "state", "reason"))
        assert gyro[g["rx_ms"]] == tuple(g[key] for key in ("seq", "x_mrad_s", "y_mrad_s", "z_mrad_s"))
    print("HTTP", len(rows), "joint K1+gyro matches", len(rows)-1, "first outside USB")
    print("Post-test data only. Right-side 45/45, stop confirmation and stable buttons are user observations.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    page, data = verify_capture()
    web(page, *usb(data))
