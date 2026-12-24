"""Offline comparison of the two C-44 USB/HTTP captures. No board access."""
from collections import Counter
from hashlib import sha256
from itertools import groupby, takewhile
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_sensor_link import export


def usb():
    raw = (HERE / "raw.bin").read_bytes()
    with gzip.open(HERE / "reads.time.gz", "rt") as reads:
        assert sum(int(r.split()[1]) for r in reads) == len(raw)
    stamps = (HERE / "rx.time").read_text().splitlines()
    assert stamps[0].startswith("opened ") and stamps[-1].startswith("closed ")
    assert [int(r.split()[1]) for r in stamps[1:-1]] == list(range(1, raw.count(b"\n") + 1))
    lines = raw.splitlines(keepends=True)
    markers = [i for i, line in enumerate(lines, 1)
               if line == b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n"]
    assert markers == [3, 197, 199]
    assert lines[197] == b"IMU_GYRO,ERROR,reset_tx_fail\r\n"
    assert raw.count(b"imu=OK,usb_err=0\r\n") == 34
    last = b"".join(lines[markers[-1]-1:])
    assert last.count(b"SENSOR_LINK,") == last.count(b"gyro_n=0,imu=reset_tx_fail,usb_err=0\r\n") == 881
    assert b"IMU_GYRO," not in last
    enc = re.findall(rb"^ENC,seq=(\d+),t_ms=\d+,tim3=32768,tim5=2147483648\r$", last, re.M)
    assert last.count(b"ENC,") == len(enc) == 881
    assert list(map(int, enc)) == list(range(1, 882))
    with TemporaryDirectory() as tmp:
        f = Path(tmp)/"final.bin"
        f.write_bytes(last)
        adc = export(f, f.with_name("sensors.csv"))
        diag = export(f, f.with_name("uart.csv"), diag=True)
        for name in ("sensors.csv", "uart.csv"):
            assert f.with_name(name).read_text() == (HERE/name).read_text()
    assert [x["state"] for x in adc] == ["PENDING"] + ["BOTH_LOW"] * 880
    assert [x["seq"] for x in adc if x["observed_blocks"] == 10] == list(range(10, 881, 10))
    assert len(diag) == 88 and all(not int(x["err"]) for x in diag)
    print("USB lines", len(lines), "markers", markers, "enc", len(enc),
          "IMU reset_tx_fail", len(enc), "diagnostics", len(diag))
    for key in ("j7_uv", "j8_uv", "pc0_pin_v", "pc1_pin_v", "pc2_bench_c", "pc3_bench_c"):
        values = [float(x[key]) for x in adc if x[key] != ""]
        print(key, len(values), min(values), max(values))
    return {a["seq"]: a for a in adc}


def web(adc):
    page = json.loads((HERE/"page.json").read_text())
    build = json.loads((HERE/"build.json").read_text())
    assert page["matches_bin"] and page["sha256"] == build["esp_page"]["sha256"]
    assert page["size"] == build["esp_page"]["bytes"]
    rows = list(map(json.loads, (HERE/"status.jsonl").read_text().splitlines()))
    new = [x for x in rows if x["boot_id"] == page["boot_id"]]
    assert len(rows) == 577 and new == rows[72:] and len(new) == 505
    assert len({x["boot_id"] for x in rows[:72]}) == 1
    for x in new:
        p, k = x["pair41"], x["k1"]
        assert p["drive"] is False and p["mode"] == "SENSOR"
        assert x["startup_state"] == "READY" and x["stm_connected"] and not x["stm_stale"]
        assert x["state"] == "FAULT" and x["reason"] == "ESTOP_ACTIVE"
        assert x["encoder_valid"] and not x["encoder_arm_valid"]
        assert x["left_count"] == x["right_count"] == "0"
        assert all(x[f] == 0 for f in ("left_pwm", "right_pwm", "left_cps", "right_cps",
                                        "vx_mmps", "w_mradps", "err", "drop"))
        assert x["stm_age_ms"] < 250 and 0 <= x["stm_t_ms"]-x["encoder_t_ms"] <= 20
        assert k["age_ms"] < 300 and k["valid"] and k["state"] == "BOTH_LOW"
        assert max(k["j7_uv"], k["j8_uv"]) <= 60000 and not x["gyro"]
        sample = adc[k["seq"]]
        assert sample["board_ms"] == k["ms"]
        assert all(sample[f] == k[f] for f in ("state", "reason", "j7_uv", "j8_uv"))
    before = list(takewhile(lambda x: x["pair41"]["state"] == "MATCH", new))
    late = sum(x["pair41"]["age_ms"] >= 150 for x in before)
    intervals = Counter(b["pair41"]["ms"]-a["pair41"]["ms"] for a,b in zip(before,before[1:]))
    assert (len(before), late) == (386, 94) and intervals == {0:96, 200:287, 400:2}
    print("K1 matched", len(new), "pre-test age >=150ms", late, "of", len(before), intervals)
    groups = []
    for (state, seq), rows in groupby(new, lambda x:(x["pair41"]["state"],x["last_seq"])):
        group = list(rows)
        groups.append((state, len(group)))
        print(state, seq, len(group), group[0]["local_time"][11:23], group[-1]["local_time"][11:23])
    assert groups == [("MATCH",386),("CHECK",1),("STALE",34),("CANCEL",1),("CHECK",2),("MATCH",81)]
    assert new[-1]["last_seq"] - new[0]["last_seq"] == 4096
    assert len(set(x["last_seq"] for x in new)) == 2
    print("Max TEL/K1 age", max(x["stm_age_ms"] for x in new),max(x["k1"]["age_ms"] for x in new))
    print("HTTP contains no per-session WebSocket echo count or final LINK result.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    for line in (HERE/"SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        assert sha256((HERE/name).read_bytes()).hexdigest() == digest, name
    web(usb())
