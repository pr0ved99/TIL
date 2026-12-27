"""C-76 SENSOR captures only. Read recorded files without opening either board."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from adc_budget_c75.verify import peaks
from adc_quality import Reader
from export_sensor_link import diagnostics, measurements
from monitor_c46 import replay


def window(folder):
    """Select the first 30 complete temperature windows after attachment."""
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        assert sha256((folder / name).read_bytes()).hexdigest() == digest, name
    adc = Reader()
    rows, audit = replay(folder, adc=adc)
    raw = (folder / "raw.bin").read_bytes().split(b"\n")
    frames = [line + b"\n" for line in raw[:-1]]
    first = next(r["seq"] for r in rows if r["seq"] % 10 == 1)

    def boundary(seq):
        key = f"CURRENT_ADC,seq={seq},".encode()
        return next(i for i, line in enumerate(frames) if line.startswith(key))

    start, stop = boundary(first), boundary(first + 300)
    lines = frames[start:stop]
    block = measurements(lines)
    assert [r["seq"] for r in block] == list(range(first, first + 300))
    assert all(r["state"] == "BOTH_LOW" for r in block)
    assert sum(r["observed_blocks"] == 10 for r in block) == 30
    chosen = [r for r in rows if first <= r["seq"] < first + 300]
    assert [(r["seq"], r["ms"]) for r in chosen] == [(r["seq"], r["board_ms"]) for r in block]
    assert len({r["boot"] for r in rows}) == 1
    assert len({r["issues"] for r in chosen}) == 1
    times = [r["ms"] for r in chosen]
    intervals = Counter(b - a for a, b in zip(times, times[1:]))
    reports = [json.loads(s) for s in (folder / "status.jsonl").read_text().splitlines()]
    assert reports and len({(r["boot_id"], r["pair41"]["stm"]) for r in reports}) == 1
    for r in reports:
        pair = r["pair41"]
        assert r["stm_connected"] and not r["stm_stale"] and r["startup_state"] == "READY"
        assert pair["mode"] == "SENSOR" and pair["state"] == "MATCH" and pair["drive"] is False
        assert r["reason"] == "ESTOP_ACTIVE" and r["k1"]["state"] == "BOTH_LOW"
        assert r["encoder_valid"] and all(r[k] == 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    unpaired = [r["seq"] for r in chosen if r.get("mode") != "SENSOR" or r.get("drive") is not False]
    gaps = re.findall(rb"SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+)", b"".join(lines))
    diag = diagnostics(lines)
    print(folder.name, "USB bytes and peaks (100 ms, 1 s)", peaks(folder))
    print("All pairs, replay warnings, Wi-Fi reports", len(rows), audit.issues, len(reports))
    print("Selected", first, first + 299, "IRQ intervals", dict(intervals), "unpaired", unpaired)
    print("Lines", dict(Counter(line.partition(b",")[0] for line in lines)))
    print("Poll, encoder maxima (ms)", *(max(map(int, column)) for column in zip(*gaps)))
    print("Link maxima", {k: max(r[k] for r in diag) for k in ("q", "lost", "err", "irq", "ore")})
    return adc, chosen, unpaired, intervals, gaps, diag


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    adc, rows, unpaired, intervals, gaps, diag = window(HERE / "sensor_off")
    assert not adc.events and rows[0]["seq"] == 341 and unpaired == [350, 351]
    assert intervals == {100: 299} and gaps == [(b"1", b"5")] * 300
    assert len(diag) == 30 and all(d["err"] == d["lost"] == d["q"] == 0 for d in diag)
