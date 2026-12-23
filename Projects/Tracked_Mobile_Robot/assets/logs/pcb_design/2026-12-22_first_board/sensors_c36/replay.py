"""Reproduce C-36 from the original USB and status streams. No device access."""
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_adc_blocks import load_ntc_table, ntc_temperature
from export_temperature_adc import read_current, read_temperature


def usb():
    data = (HERE / "raw.bin").read_bytes()
    with gzip.open(HERE / "reads.time.gz", "rt") as reads:
        assert sum(int(line.split()[1]) for line in reads) == len(data)
    times = (HERE / "rx.time").read_text().splitlines()
    assert times[0].startswith("opened ") and times[-1].startswith("closed ")
    assert len(times) - 2 == data.count(b"\n") == 2552 and data.endswith(b"\r\n")
    enc = re.findall(rb"^ENC,seq=(\d+),t_ms=\d+,tim3=(\d+),tim5=(\d+)\r$", data, re.M)
    assert [int(e[0]) for e in enc] == list(range(1,624))
    assert {e[1:] for e in enc} == {(b"32768", b"2147483648")}
    assert re.findall(rb"^SENSOR_LINK,.*?usb_err=(\d+)\r$", data, re.M) == [b"0"] * 623
    adc, temp = read_current(BytesIO(data)), read_temperature(BytesIO(data))
    assert [r["seq"] for r in adc] == list(range(1,623))
    assert [r["seq"] for r in temp] == list(range(10,621,10))
    assert all(r["observed_blocks"] == 10 for r in temp)
    return times, adc, temp


def compare_status(adc):
    rows = [json.loads(line) for line in (HERE / "status.jsonl").read_bytes().splitlines()]
    connected = [s for s in rows if s["stm_connected"] and not s["stm_stale"]]
    assert len(rows) == 417 and len(connected) == 415
    assert all(s["startup_state"] == "FAILED" for s in rows)
    assert all(s["reason"] == "ESTOP_ACTIVE" and
               all(s[key] == 0 for key in ("left_pwm", "right_pwm", "left_cps", "right_cps", "err", "drop"))
               for s in connected)
    keys = {(r["seq"], r["board_ms"]) for r in adc}
    k1 = [s["k1"] for s in connected if s["k1"] and s["k1"]["valid"]]
    assert [k["state"] for k in k1] == ["PENDING"] + ["BOTH_LOW"] * 413
    assert all((k["seq"], k["ms"]) in keys for k in k1)
    print("K1 matches", len(k1), "of", len(rows), "responses. Max J7/J8 (uV)",
          max(k["j7_uv"] for k in k1), max(k["j8_uv"] for k in k1))


def compare_windows(times, adc, temp):
    table = load_ntc_table()
    stream = StringIO()
    output = csv.writer(stream, lineterminator="\n")
    output.writerow(("rx_kst", "first_seq", "last_seq", "end_board_ms", "j3_mean_v", "j4_mean_v",
                     "j5_counts", "j6_counts", "j5_nominal_c", "j6_nominal_c"))
    for i, row in enumerate(temp):
        blocks = adc[10*i:10*i+10]
        assert blocks[-1]["seq"] == row["seq"] and blocks[-1]["board_ms"] == row["board_ms"]
        volts = [mean(float(b[p]) for b in blocks) for p in ("pc0_pin_v", "pc1_pin_v")]
        counts = [row[p] for p in ("pc2_counts", "pc3_counts")]
        values = [ntc_temperature(float(q), 10000, table) for q in counts]
        assert None not in values
        stamp, line = times[row["source_line"]].split()
        assert int(line) == row["source_line"]
        output.writerow((stamp, blocks[0]["seq"], row["seq"], row["board_ms"],
                         *(f"{v:.7f}" for v in volts), *counts, *(f"{v:.5f}" for v in values)))
    # The two last 100 ms blocks contribute to voltage statistics but do not form a full second.
    assert len(adc) - len(temp)*10 == 2
    target = HERE / "windows.csv"
    if sys.argv[1:] == ["--create"]:
        with target.open("x", encoding="utf-8", newline="") as f:
            f.write(stream.getvalue())
    assert target.read_bytes() == stream.getvalue().encode()
    print("ADC / complete windows", len(adc), len(temp))
    for key in ("pc0_pin_v", "pc1_pin_v", "pc2_counts", "pc3_counts"):
        volts = key.endswith("_v")
        series = [float(row[key]) for row in (adc if volts else temp)]
        if not volts:
            series = [ntc_temperature(counts, 10000, table) for counts in series]
        print(key[:3], "V" if volts else "nominal C", "min / mean / max",
              *(round(n, 6) for n in (min(series), mean(series), max(series))))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the data")
    if sys.argv[1:] != ["--create"]:
        for line in (HERE / "SHA256SUMS").read_text().splitlines():
            digest, name = line.split()
            assert sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    times, adc, temp = usb()
    compare_status(adc)
    compare_windows(times, adc, temp)
