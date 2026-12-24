"""C-45 offline verification. The raw USB and HTTP inputs include the Run transition."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT / "03_Firmware/tests"), str(ROOT / "04_PC_Serial_Control/tools")]
from imu_c45.audit import inspect
from export_sensor_link import measurements, diagnostics


def usb_order():
    # Host enumeration timestamps do not identify the electrical power-on edges.
    events = [row.split() for row in (HERE / "usb_events.txt").read_text().splitlines()]
    assert [e[2] for e in events] == ["1-2.3:", "3-1:", "3-1:", "1-2.3:",
                                      "3-1:", "1-2.3:", "1-2.3:", "3-1:"]
    assert [e[3] for e in events] == ["New", "New", "USB", "USB"] * 2
    t = [datetime.fromisoformat(e[0]) for e in events]
    assert t == sorted(t)
    print("USB enumeration/disconnect gaps (s)", [round((b-a).total_seconds(), 3)
                                                   for a,b in zip(t[::2], t[1::2])])
    raw = (HERE / "run2/raw.bin").read_bytes().splitlines()
    times = (HERE / "run2/rx.time").read_text().splitlines()
    reports = [datetime.fromisoformat(times[i].split()[0]) for i,row in enumerate(raw,1)
               if row.startswith(b"LINK_ERR,")]
    assert t[4] < reports[0] < t[5] < reports[-1] < t[6]
    print("First UART report before ESP32 enumeration (ms)",
          round((t[5]-reports[0]).total_seconds()*1000))


def capture(name, start):
    folder = HERE / name
    raw = (folder / "raw.bin").read_bytes()
    with gzip.open(folder / "reads.time.gz", "rt") as f:
        assert sum(int(row.split()[1]) for row in f) == len(raw)
    stamps = (folder / "rx.time").read_text().splitlines()
    assert stamps[0].startswith("opened ") and stamps[-1].startswith("closed ")
    assert [int(s.split()[1]) for s in stamps[1:-1]] == list(range(1, raw.count(b"\n")+1))
    # Attribute the first packet to C-45 only when followed by the new diagnostic.
    prefix = b"IMU_PKT,len=276,ch=0,seq=0,data0=00\r\nIMU_START,v=45,"
    assert raw.count(prefix) == 1 and raw.index(prefix) == start
    assert raw[:start].count(b"\n") == (238 if name == "run1" else 0)
    data = raw[start:]
    assert data.isascii() and data.endswith(b"\r\n")
    assert data.count(b"IMU_GYRO,TX_OK\r\n") == 1
    assert data.count(b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n") == 1
    trace = [row for row in data.splitlines() if row.startswith(b"IMU_START,")]
    assert len(trace) == 2 and trace[0] == trace[1]  # original + USB replay
    print(name, stamps[0], stamps[-1], "C-45 offset", start)
    return data


def usb(data, cold):
    metrics = inspect(data)
    assert not metrics["failures"] and len(metrics["attempts"]) == 1
    attempt = metrics["attempts"][0]
    assert attempt["try"] == "1" and attempt["scl"] == attempt["sda"] == "1"
    assert (int(attempt["int_ms"]), int(attempt["ms"])) == ((221, 345) if cold else (97, 221))
    enc = [tuple(map(int,m)) for m in re.findall(
        rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$",data,re.M)]
    assert len(enc) == data.count(b"ENC,") == metrics["statuses"] == (435 if cold else 366)
    assert all(r[0] == i and r[2:] == (32768, 2147483648) for i,r in enumerate(enc, 1))
    gyro = [tuple(map(int,m)) for m in re.findall(
        rb"^IMU_GYRO,rx_ms=(\d+),seq=(\d+),x_mrad_s=(-?\d+),y_mrad_s=(-?\d+),z_mrad_s=(-?\d+)\r$",data,re.M)]
    assert len(gyro) == metrics["gyro"] == (431 if cold else 362)
    assert all(m[1] == i % 256 for i,m in enumerate(gyro))
    gaps = [b[0]-a[0] for a,b in zip(gyro,gyro[1:])]
    assert min(gaps) > 0 and max(gaps) == (101 if cold else 102)
    assert [int(s) for s in re.findall(rb",gyro_n=(\d+),imu=OK,usb_err=0\r$",data,re.M)] == list(range(1,len(gyro)+1))
    assert data.count(b",gyro_n=0,imu=WAIT,usb_err=0\r\n") == 4
    lines = data.splitlines(keepends=True)
    adc, diag = measurements(lines), diagnostics(lines)
    assert len(adc) == len(enc)-1 and data.count(b"TEMP_AVG,") == len(adc)//10
    assert Counter(r["state"] for r in adc) == {"PENDING":1, "BOTH_LOW":len(adc)-1}
    assert max(max(r["j7_uv"], r["j8_uv"]) for r in adc) < 22000
    expected = dict(err=14,irq=14,fe=4,ne=11,waits=4) if cold else {}
    assert len(diag) == (43 if cold else 36)
    for i, row in enumerate(diag,1):
        assert row["ms"] == i*1000 and all(
            value == expected.get(key,0) for key,value in row.items() if key not in ("ms","q"))
    print("gyro",len(gyro),"first/last ms",gyro[0][0],gyro[-1][0],"gaps",min(gaps),max(gaps),
          "ADC",len(adc),"UART",diag[0]["err"],diag[-1]["err"])
    return {a["board_ms"]:a for a in adc}, {g[0]:g[1:] for g in gyro}


def web(name, cold, channels, gyro):
    folder = HERE / name
    page = json.loads((folder/"page.json").read_text())
    expected = json.loads((HERE/"build.json").read_text())["esp_page"]
    assert page["matches_bin"] and page["sha256"] == expected["sha256"] and page["size"] == expected["bytes"]
    http = list(map(json.loads,(folder/"status.jsonl").read_text().splitlines()))
    assert len(http) == (247 if cold else 291)
    assert all(r["boot_id"] == page["boot_id"] and r["pair41"]["drive"] is False for r in http)
    # The old program, download and link transition are retained, never mixed with the new time axis.
    if not cold:
        assert all(r["pair41"]["state"] != "RESTART" for r in http[:48])
        assert http[48]["stm_t_ms"] == 434 and http[48]["gyro"] is None
        http = http[48:]
    joint = 0
    for i,r in enumerate(http):
        assert r["startup_state"] == "READY" and not r["stm_stale"] and r["stm_connected"]
        assert r["pair41"]["mode"] == "SENSOR" and r["pair41"]["state"] == ("MATCH" if cold else "RESTART")
        assert r["state"] == "FAULT" and r["reason"] == "ESTOP_ACTIVE" and not r["encoder_arm_valid"]
        assert r["encoder_valid"] and r["left_count"] == r["right_count"] == "0"
        assert all(r[k] == 0 for k in ("left_pwm","right_pwm","left_cps","right_cps","vx_mmps","w_mradps","drop"))
        assert r["err"] == (14 if cold else 0)
        k,g = r["k1"],r["gyro"]
        assert k["valid"] and k["state"] == "BOTH_LOW"
        a = channels[k["ms"]]
        assert all(a[key]==k[key] for key in ("seq","j7_uv","j8_uv","state","reason"))
        if g is None:
            assert not cold and not i
            continue
        assert gyro[g["rx_ms"]] == tuple(g[key] for key in ("seq","x_mrad_s","y_mrad_s","z_mrad_s"))
        joint += 1
    print("HTTP",len(http),"matched gyro+K1",joint)
    assert joint == (247 if cold else 242)
    return page["boot_id"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    for entry in (HERE/"SHA256SUMS").read_text().splitlines():
        digest,path = entry.split()
        assert sha256((HERE/path).read_bytes()).hexdigest() == digest, path
    usb_order()
    first = web("run1", False, *usb(capture("run1", 16486), False))
    second = web("run2", True, *usb(capture("run2", 0), True))
    assert first != second
