"""Offline C-39 replay. Preserve the entire capture, including download boundaries."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_sensor_link import export


def last_boot():
    raw = (HERE / "raw.bin").read_bytes()
    with gzip.open(HERE / "reads.time.gz", "rt") as reads:
        assert sum(int(line.split()[1]) for line in reads) == len(raw)
    times = (HERE / "rx.time").read_text().splitlines()
    assert times[0].startswith("opened ") and times[-1].startswith("closed ")
    assert [int(t.split()[1]) for t in times[1:-1]] == list(range(1, raw.count(b"\n") + 1))
    # Count LF exactly like the recorder. Pre-download bytes contain isolated CRs.
    marker = b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n"
    starts = [m.start() for m in re.finditer(b"(?m)^" + re.escape(marker), raw)]
    assert [raw[:k].count(b"\n") + 1 for k in starts] == [4242, 4249]
    assert starts[-1] == 304518
    data = raw[starts[-1]:]
    assert data.isascii() and data.endswith(b"\r\n")
    enc = re.findall(rb"^ENC,seq=(\d+),t_ms=\d+,tim3=(\d+),tim5=(\d+)\r$", data, re.M)
    assert [int(v[0]) for v in enc] == list(range(1, 748))
    assert {v[1:] for v in enc} == {(b"32768", b"2147483648")}
    assert data.count(b"ENC,") == data.count(b"SENSOR_LINK,") == 747
    assert data.count(b"imu=OK,usb_err=0\r\n") == 747
    print("Last boot from LF line 4249,", len(data), "bytes, 747 stationary ENC")
    return data


def sensors(data):
    with TemporaryDirectory() as name:
        path = Path(name) / "last.bin"
        path.write_bytes(data)
        sensor = export(path, path.with_name("sensors.csv"))
        diag = export(path, path.with_name("uart.csv"), diag=True)
        for csv in ("sensors.csv", "uart.csv"):
            assert (HERE / csv).read_text() == path.with_name(csv).read_text()
    assert len(diag) == 74 and all(not v for t in diag for k, v in t.items() if k != "ms")
    assert [a["seq"] for a in sensor] == list(range(1, 749))
    assert [a["board_ms"] for a in sensor] == list(range(136, 74837, 100))
    assert [a["state"] for a in sensor] == ["PENDING"] + ["BOTH_LOW"] * 747
    temp = [a for a in sensor if a["observed_blocks"] == 10]
    assert [a["seq"] for a in temp] == list(range(10, 741, 10))
    print(len(sensor), "current/K1 pairs,", len(temp), "full temperature windows,", len(diag), "clean LINK_ERR")
    for key in ("j7_uv", "j8_uv", "pc0_pin_v", "pc1_pin_v", "pc2_bench_c", "pc3_bench_c"):
        values = [float(a[key]) for a in (temp if key.endswith("_c") else sensor)]
        print(key, "min / mean / max", min(values), round(statistics.mean(values), 6), max(values))
    return {a["seq"]: a for a in sensor}


def compare_status(samples):
    build = json.loads((HERE / "build.json").read_text())
    page = json.loads((HERE / "page.json").read_text())
    assert page["matches_bin"] and page["size"] == build["esp_page"]["bytes"] == 44002
    assert page["sha256"] == build["esp_page"]["sha256"]
    before = json.loads((HERE / "before.json").read_text())
    all_rows = list(map(json.loads, (HERE / "status.jsonl").read_text().splitlines()))
    old, new = all_rows[:751], all_rows[751:]
    assert all(r["boot_id"] == before["boot_id"] and r["startup_state"] == "FAILED" for r in old)
    assert sum(r["stm_stale"] for r in old) == 28
    timed_out = (HERE / "wifi.log").read_text().splitlines()
    assert len(timed_out) == 12 and all(old[-1]["local_time"] < x.split()[0] < new[0]["local_time"]
                                        for x in timed_out)
    assert len(new) == 410 and page["boot_id"] != before["boot_id"]
    for r in new:
        assert r["boot_id"] == page["boot_id"] and r["startup_state"] == "READY"
        assert r["startup_reason"] == "-" and r["stm_connected"] and not r["stm_stale"]
        assert r["state"] == "FAULT" and r["reason"] == "ESTOP_ACTIVE" and r["encoder_valid"]
        assert r["left_count"] == r["right_count"] == "0"
        assert all(r[k] == 0 for k in ("err", "drop", "left_pwm", "right_pwm",
                                        "left_cps", "right_cps", "vx_mmps", "w_mradps"))
        k = r["k1"]
        assert k["valid"] and k["age_ms"] < 100
        a = samples[k["seq"]]
        assert a["board_ms"] == k["ms"]
        assert all(a[field] == k[field] for field in ("j7_uv", "j8_uv", "state", "reason"))
    assert all(b["k1"]["seq"] > a["k1"]["seq"] for a, b in zip(new, new[1:]))
    print(len(new), "C-39 READY, all K1 matched, max K1 age", max(r["k1"]["age_ms"] for r in new), "ms")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    for entry in (HERE / "SHA256SUMS").read_text().splitlines():
        digest, file = entry.split()
        assert hashlib.sha256((HERE / file).read_bytes()).hexdigest() == digest, file
    compare_status(sensors(last_boot()))
