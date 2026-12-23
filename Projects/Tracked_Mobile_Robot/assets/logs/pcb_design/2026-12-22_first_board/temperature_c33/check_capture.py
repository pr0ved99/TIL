"""Offline C-33 replay. Connector identity and resistance come from the bench log."""
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from compare_temperature_resistor import compare
from export_temperature_adc import read_temperature, read_current


def replay(folder, connector, ohm):
    raw = (folder / "raw.bin").read_bytes()
    with gzip.open(folder / "reads.time.gz", "rt") as reads:
        assert sum(int(row.split()[1]) for row in reads) == len(raw)
    times = (folder / "rx.time").read_text().splitlines()
    assert times[0].startswith("opened ") and times[-1].startswith("closed ")
    assert len(times) == raw.count(b"\n") + 2
    # The hub can disconnect partway through the final USB record.
    data = raw[:raw.rfind(b"\n") + 1]
    tail = raw[len(data):]
    if tail:
        assert tail.startswith((b"IMU_GYRO,", b"ENC,"))
    assert data.count(b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n") == 1
    assert data.count(b"ENC_SELF_TEST,") == 1
    current = read_current(BytesIO(data))
    temp = read_temperature(BytesIO(data))
    assert current[0]["seq"] == 1 and len(temp) == len(current) // 10
    assert all(r["observed_blocks"] == 10 for r in temp)
    pair = compare(BytesIO(data), connector, ohm)
    for item in pair:
        item["run"] = folder.name
    enc = re.findall(rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", data, re.M)
    assert enc and len(enc) == data.count(b"ENC,seq=")
    assert all(int(r[0]) == i for i, r in enumerate(enc, 1))
    assert {r[2:] for r in enc} == {(b"32768", b"2147483648")}
    statuses = [json.loads(row) for row in (folder / "status.jsonl").read_bytes().splitlines()]
    valid = [r for r in statuses if r["stm_connected"] and not r["stm_stale"]
             and r.get("k1") and r["k1"]["valid"]]
    blocks = {(r["seq"], r["board_ms"]) for r in current}
    for r in valid:
        assert r["reason"] == "ESTOP_ACTIVE"
        assert all(r[k] == 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
        assert r["k1"]["state"] in ("PENDING", "BOTH_LOW")
        assert r["err"] == r["drop"] == 0
    matched = sum((r["k1"]["seq"], r["k1"]["ms"]) in blocks for r in valid)
    assert matched == len(valid) > 0
    print(folder.name, "tail bytes", len(raw)-len(data), "current", len(current),
          "temp", len(temp), "ENC", len(enc), "K1 matched/valid/total",
          matched, len(valid), len(statuses))
    boots = {r["boot_id"] for r in statuses}
    assert len(boots) == 1
    return pair, boots.pop()


def check():
    if not __debug__:
        raise RuntimeError("Run without -O for evidence checks")
    for line in (HERE / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        assert sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    rows = []
    esp_boots = []
    with (HERE / "runs.csv").open(encoding="utf-8") as data:
        for run in csv.DictReader(data):
            pair, boot = replay(HERE / run["run"], run["connector"], int(run["ohm"]))
            rows.extend(pair)
            esp_boots.append(boot)
    assert len(esp_boots) == 6 and len(set(esp_boots)) == 5
    assert esp_boots[-1] == esp_boots[-2]
    for pin in ("pc2", "pc3"):
        points = [r for r in rows if r["pin"] == pin and r["setup"] == "resistor"]
        assert [r["resistor_ohm"] for r in points] == [9940, 4150, 1661]
        assert all(a["min_counts"] > b["max_counts"] for a, b in zip(points, points[1:]))
    print("Max open-input change (counts)",
          max(abs(r["delta_counts"]) for r in rows if r["setup"] == "open"))
    columns = ["run", "connector", "pin", "setup", "resistor_ohm", "first_seq", "last_seq",
               "n", "mean_counts", "min_counts", "max_counts", "sd_counts", "open_counts",
               "delta_counts", "nominal_counts", "nominal_resistor_c", "nominal_input_c"]
    output = StringIO()
    writer = csv.DictWriter(output, columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path = HERE / "comparison.csv"
    if sys.argv[1:] == ["--write"]:
        with path.open("x", encoding="utf-8", newline="") as out:
            out.write(output.getvalue())
    assert output.getvalue() == path.read_text(encoding="utf-8")
    print("Replayed", len(rows)//2, "boots")


if __name__ == "__main__":
    check()
