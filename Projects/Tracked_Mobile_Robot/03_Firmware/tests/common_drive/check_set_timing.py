"""Check DV1 SET timing on a synthetic clock. No serial ports or physical motion."""
import argparse
from itertools import groupby
from pathlib import Path
import re
import subprocess
import tempfile

from check_target_order import HERE, LOG, SHARED, rows
from check_wire_common import run
from check_wire_rx import SAMPLE
from drive_wire import frame

HEADER = "drive_set_timing.h"


def session(data, owner, back, forward, delay=0):
    """Origin is the BEGIN ACK. Only SET 115 incurs the optional extra delay."""
    ack, reply, last_rx, deadline = 1, 1, 0, 200
    for row in data:
        number, seq, ms, left, right, budget = (
            int(row[k]) for k in ("number", "seq", "ms", "left_cps", "right_cps", "remaining_ms"))
        send = ms + back
        hold = send - (last_rx + back)
        extra = delay if seq == 115 else 0
        now = send + forward + extra
        assert 0 <= hold < 200
        payload = f"{seq:08X},{budget:03d},{left:+05d},{right:+05d},{ack:08X},{hold:03d}"
        event = int(row["phase0"] == "APPLIED")
        wire = frame("SET", 100 + number, payload, owner)
        entry = f"{now} {event} ".encode("ascii") + wire
        if now >= deadline:
            yield entry, "EXPIRED"
            break
        # Independent absolute deadline on the fixture clock. The return trip is
        # charged conservatively, even if it predates creation of this target.
        deadline = send + budget - back
        assert deadline > now
        yield entry, f"{seq} {left} {right} {deadline - now}"
        last_rx = now
        ack = reply + 1
        reply = ack + event


def check(tmp, flags):
    archive = rows(LOG / "2026-12-30_common_drive/targets.csv")
    routes = {name: list(data) for name, data in groupby(archive, key=lambda row: row["case"])}
    assert {key: len(v) for key, v in routes.items()} == {"arrive": 172, "cancel": 84, "cancel100": 81}
    cases = []
    for owner in ("B", "R"):
        for back, forward in ((0, 0), (12, 9)):
            for data in routes.values():
                result = list(session(data, owner, back, forward))
                assert len(result) == len(data) and all(value != "EXPIRED" for _, value in result)
                cases.extend(result)
    assert len(cases) == 1348
    data = routes["cancel100"]
    i = next(i for i, row in enumerate(data) if row["seq"] == "115")
    assert data[i-1]["seq"] == "113"
    for back, forward, delay, expected in ((0, 0, 67, "115 500 495 101"), (0, 0, 68, "EXPIRED"),
                                           (12, 9, 46, "115 500 495 101"), (12, 9, 47, "EXPIRED")):
        result = list(session(data[:i+1], "R", back, forward, delay))
        assert len(result) == i+1 and result[-1][1] == expected
        cases.extend(result)
    output = run(tmp, "set_timing", flags, b"".join(line for line, _ in cases))
    for (line, wanted), got in zip(cases, output.decode("ascii").splitlines(), strict=True):
        if wanted != got:
            raise AssertionError(f"{line!r}: expected {wanted!r}, got {got!r}")
    print("C11", *flags, "1348 replayed SETs, 4 deadline scenarios, ACK and range checks OK")


def prepare(tmp, guide):
    if guide:
        doc = (HERE / "set_timing.md").read_text(encoding="utf-8")
        code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_SET_TIMING_H\n.*?)^```$", doc, re.M | re.S)
        assert SAMPLE.decode("ascii") in doc
        (tmp / HEADER).write_text(code, encoding="utf-8")
    elif not (SHARED / HEADER).is_file():
        raise FileNotFoundError(SHARED / HEADER)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="compile the block from set_timing.md")
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable Python assertions")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        try:
            prepare(tmp, args.guide)
        except FileNotFoundError as exc:
            parser.error(f"missing file {exc}")
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-DTMR_TRACK183_ENABLED=0", "-I", tmp, "-I", SHARED,
                        "-fsyntax-only", HERE / "set_timing_host.c"], check=True)
        for flags in ([], ["-fshort-enums"]):
            check(tmp, flags)
        print("Checked:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
