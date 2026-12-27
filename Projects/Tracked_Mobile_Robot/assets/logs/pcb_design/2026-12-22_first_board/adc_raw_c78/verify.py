"""C-78. Check the recorded run, including the transition from C-76. Offline only."""
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import re
from statistics import correlation, pstdev
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[4] / "04_PC_Serial_Control/tools"), str(HERE.parent)]
from adc_raw import read, export, TAG
from adc_quality import Reader, PINS
from export_current_adc import read_current
from export_sensor_link import measurements, diagnostics
from adc_budget_c75.verify import peaks
from monitor_c46 import replay, pc_ms


def main():
    d = HERE / "sensor"
    for line in (d / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        assert sha256((d / name).read_bytes()).hexdigest() == digest, name
    with (d / "raw.bin").open("rb") as f:
        lines = list(f)
    marks = (d / "rx.time").read_text().splitlines()
    at = [pc_ms(t.split()[0]) for t in marks[1:-1]]
    assert len(lines) == len(at) == 4964
    adc = Reader()
    rows, audit = replay(d, adc=adc)
    assert audit.issues == 2 and audit.problem == "SENSOR_LINK"
    assert Counter((r["boot"], r["issues"]) for r in rows) == {(1, 1): 416, (2, 2): 377}
    assert b"CURRENT_ADC,seq=19925," in lines[0] and not lines[0].startswith(b"CURRENT_ADC")
    assert lines[2584].startswith(b"SENSOR_LINK,") and b"IMU_PKT," in lines[2584]
    assert lines[2587].startswith(b"ENC_SELF_TEST,")
    summaries = [e for e in adc.events if e["boot"] == 2]
    assert [e["seq"] for e in summaries] == list(range(1, 378))
    assert all(e["kind"] == "summary" and e["paired"] and not e["dropped"] for e in summaries)
    assert all(b["ms"]-a["ms"] == 100 for a, b in pairwise(summaries))
    assert not any(t.startswith(b"ADCF1") for t in lines)

    def boundary(n):
        return next(i for i, t in enumerate(lines) if t.startswith(f"CURRENT_ADC,seq={n},".encode()))

    start, end = boundary(11), boundary(311)
    window = lines[start:end]
    block = measurements(window)
    assert [r["seq"] for r in block] == list(range(11, 311))
    assert all(r["state"] == "BOTH_LOW" for r in block)
    assert sum(r["observed_blocks"] == 10 for r in block) == 30
    for tag in (b"CURRENT_ADC,", b"K1,", b"ADCQ1,", b"IMU_GYRO,", b"ENC,", b"SENSOR_LINK,"):
        assert sum(t.startswith(tag) for t in window) == 300
    gaps = re.findall(rb"SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+)", b"".join(window))
    assert gaps == [(b"3", b"5")]*300
    assert all(t.endswith(b",tim3=32768,tim5=2147483648\r\n") for t in window if t.startswith(b"ENC,"))
    diag = diagnostics(window)
    assert len(diag) == 30 and not any(r[k] for r in diag for k in ("err", "lost", "q"))
    assert {e["seq"] for e in summaries[10:310] if e["ndtr_before"]-e["ndtr_after"] != 28} == {201}
    assert summaries[200]["ndtr_before"]-summaries[200]["ndtr_after"] == 35
    reports = [json.loads(s) for s in (d / "status.jsonl").read_text().splitlines()]
    chosen = [r for r in reports if at[start] <= pc_ms(r["local_time"]) < at[end]]
    assert len(chosen) == 200 and len({r["boot_id"] for r in reports}) == 1
    for r in chosen:
        pair = r["pair41"]
        assert pair["mode"] == "SENSOR" and pair["state"] == "RESTART" and pair["drive"] is False
        assert r["reason"] == "ESTOP_ACTIVE" and r["k1"]["state"] == "BOTH_LOW"
        assert not r["stm_stale"] and all(r[k] == 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))

    sample = read(lines)
    assert (sample.seq, sample.ms, sample.block_id) == (201, 20334, 0xBEF7B152)
    assert len(sample.binary()) == 2800
    with TemporaryDirectory() as folder:
        result = Path(folder) / "result"
        export(sample, result)
        for name in ("scans.le16", "scans.csv", "review.html"):
            assert (result/name).read_bytes() == (HERE/"result"/name).read_bytes(), name
    parts = [i for i, t in enumerate(lines) if t.startswith(TAG)]
    assert len(parts) == 40 and sum(len(lines[i]) for i in parts) == 5956
    assert boundary(201) < parts[0] < parts[-1] < boundary(241)
    assert at[parts[-1]] - at[parts[0]] == 3900
    for tag in (b"IMU_GYRO,", b"ENC,", b"SENSOR_LINK,", b"ADCQ1,"):
        assert sum(t.startswith(tag) for t in lines[boundary(201):boundary(241)]) == 40
    print("Bytes and peaks (100 ms / 1 s)", peaks(d))
    print("30 s bytes", sum(map(len, window)), "Wi-Fi", len(chosen), "reports")
    print("Snapshot emission", marks[parts[0]+1], marks[parts[-1]+1])
    cols = list(zip(*sample.rows))
    for stat, col in zip(sample.statistics(), cols, strict=True):
        i = stat["step_at"]
        print(stat, "step", i-1, col[i-1], "->", i, col[i])
    assert tuple(PINS[3:5]) == ("j3", "j4")
    print("J3 and J4 correlation at same scan", correlation(cols[3], cols[4]))
    target = read_current([lines[boundary(201)]])[0]
    scale = 3300 * int(target["vrefint_cal_counts"]) / float(target["vrefint_counts"]) / 4095
    print("mV per code", scale, "single-scan SD, mV", *(pstdev(c)*scale for c in cols[3:5]))
    print("SD of 300 means, mV", *(pstdev(float(r[f"pc{i}_pin_v"]) for r in block)*1000 for i in (0, 1)))
    print("C-78 PASS: 40 packets, 200 scans, 300 paired summaries in window")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    main()
