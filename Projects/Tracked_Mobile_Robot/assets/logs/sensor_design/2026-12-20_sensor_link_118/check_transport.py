"""Offline sizing and reconstruction of the proposed two-row ground log.
No device, WebSocket, actuation, or controller simulation. Run with python3 -B.
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ESP = ROOT / "03_Firmware/esp32_wifi_link/main/wifi_link_main.c"
SOURCE = HERE.parent / "2026-12-20_sensor_link_116/room02_3519510854_1_1.csv"
U32 = 2**32 - 1
FIELDS = ("ms", "applied_ms", "cps_L", "cps_R", "pm_L", "pm_R")


def encoded(packet):
    return json.dumps(packet, separators=(",", ":"), ensure_ascii=False).encode()


def frame(rows, n):
    # Stress the width of individual fields. This is not a valid motion state.
    return dict(kind="pv_state", boot=U32, session=U32, owner=U32, sel=U32, ticket=U32,
                target=0, phase="UNCONFIRMED", proposed=90, index=2, level=90,
                miss="0"*16, sides=3, reason="x"*32, fresh=False, left=-100, right=-100,
                lc=-2147483648, rc=-2147483648, goal=500, updates=n, ctl="PI_GROUND",
                capL=n, capR=n, g=[U32, U32, *rows[max(0, n-2):n]])


def recover(frames):
    """Check row continuity for a single owner after start. Never determines PASS or stop."""
    key = None
    rows = []
    for f in frames:
        arm, origin, *tail = f["g"]
        group = f["boot"], f["session"], f["owner"], f["sel"], arm, origin
        if (key is not None and group != key) or f["owner"] != f["session"]:
            raise ValueError("identity")
        key = group
        n = f["updates"]
        if f["ctl"] != "PI_GROUND" or f["goal"] != 500 or not 1 <= n <= 17:
            raise ValueError("mode or count")
        if n < len(rows) or len(tail) != min(n, 2) or n-len(tail) > len(rows):
            raise ValueError("sequence")
        for i, row in enumerate(tail, n-len(tail)):
            if len(row) != 6 or not all(type(v) is int for v in row):
                raise ValueError("format")
            ms, applied, left, right, lp, rp = row
            if (not 300 <= ms <= applied < 2000 or applied-ms > 20
                    or not (0 < left < 1000 and 0 < right < 1000)
                    or not (0 < lp <= 100 and 0 < rp <= 100)):
                raise ValueError("bounds")
            if i < len(rows):
                if row != rows[i]:
                    raise ValueError("conflict")
            elif rows and not 100 <= ms-rows[-1][0] <= 120:
                raise ValueError("timing")
            else:
                rows.append(row)
    return rows


def run():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    src = ESP.read_text()
    assert "char control[512];" in src and "#define WS_PERIOD_MS 50U" in src
    assert "dp.corrections >= sizeof dp.rows" in src
    with SOURCE.open() as inp:
        data = list(csv.DictReader(inp))
    assert len(data) == 47
    prefix = [list(map(int, (r[k] for k in FIELDS))) for r in data[:7]]
    assert all(r["goal_L"] == r["goal_R"] == "500" for r in data[:7])
    assert data[7]["goal_L"] != "500"
    assert recover([frame(prefix, n) for n in (1, 2, 2, 4, 6, 7)]) == prefix

    # Fixed synthetic limits, not observations of a 2 s drive.
    rows = [[ms, ms, 999, 999, 100, 100] for ms in range(399, 2000, 100)]
    assert len(rows) == 17
    widths = {n: len(encoded(frame(rows, n))) for n in (1, 2, 17)}
    assert max(widths.values()) + 1 <= 512
    full = len(encoded(dict(frame(rows, 17), g=[U32, U32, *rows])))
    assert full + 1 > 512
    # A lost last snapshot is detectable only if there is an independent final count.
    for omitted in range(1, 17):
        stream = [frame(rows, n) for n in range(1, 18) if n != omitted]
        assert recover(stream) == rows
    assert len(recover([frame(rows, i) for i in range(1, 17)])) == 16

    a, b = frame(rows, 1), frame(rows, 2)
    cases = {
        "sequence": [a, frame(rows, 4)],
        "identity": [a, dict(b, boot=1)],
        "conflict": [a, dict(b, g=[U32, U32, [399, 399, 850, 999, 100, 100], rows[1]])],
        "mode or count": [a, dict(b, updates=18)],
        "bounds": [frame([[1999, 2000, 500, 500, 90, 90]], 1)],
        "timing": [frame([rows[0], rows[2]], 2)],
    }
    for why, trace in cases.items():
        try:
            recover(trace)
        except ValueError as e:
            assert str(e) == why
        else:
            raise AssertionError(why)
    print(json.dumps(dict(scope="offline transport design only", source_rows=len(prefix),
                          compact_bytes=widths, all_17_bytes=full,
                          control_capacity_including_NUL=512, single_gap_cases=16,
                          rejected=list(cases), missing_tail="incomplete without terminal evidence"), indent=2))


if __name__ == "__main__":
    run()
