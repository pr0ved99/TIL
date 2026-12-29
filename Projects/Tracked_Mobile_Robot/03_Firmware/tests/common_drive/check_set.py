"""Compare C SET frames with the DV1 worksheet and archived target pairs on the PC."""
import argparse
from itertools import groupby
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from check_target_order import HERE, LOG, SHARED, rows

sys.path.insert(0, str(HERE.parents[2] / "05_ROS2_Integration/bench/nav2_first_goal"))
from drive_wire import decode_set, frame

HEADER = "drive_set.h"


def vectors():
    # Both owners replay the same targets in independent sessions, as in drive_wire.py.
    records = rows(LOG / "2026-12-30_common_drive/targets.csv")
    assert len(records) == 337
    for owner in ("B", "R"):
        for _, group in groupby(records, key=lambda row: row["case"]):
            previous = 0
            for index, row in enumerate(group, 1):
                seq, budget, left, right = (int(row[k]) for k in
                                            ("seq", "remaining_ms", "left_cps", "right_cps"))
                assert index == int(row["number"]) and seq > previous
                # One simulated ACK per request. No clock readings in this fixture.
                yield owner, index, previous, seq, budget, left, right, index, 0
                previous = seq

    yield "R", 2, 1, 2, 167, 492, 500, 2, 61
    # Independent examples with a distinct reference number and signed limits.
    for left, right in ((0, 0), (0, -1), (-1, 0), (500, -497), (-8000, 8000), (8000, -8000)):
        yield "B", 3, 2, 4, 1, left, right, 7, 199


def check(exe):
    cases = list(vectors())
    data = "".join(" ".join(map(str, row)) + "\n" for row in cases)
    result = subprocess.run([exe], input=data.encode("ascii"), stdout=subprocess.PIPE, check=True)
    for row, line in zip(cases, result.stdout.splitlines(keepends=True), strict=True):
        owner, index, _, seq, budget, left, right, ref, hold = row
        tx = 100 + index
        payload = f"{seq:08X},{budget:03d},{left:+05d},{right:+05d},{ref:08X},{hold:03d}"
        assert line == frame("SET", tx, payload, owner), (row, line)
        assert decode_set(line) == (owner, (11, 22, 1, tx, seq, ref), budget, left, right, hold)
    return len(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="compile the C block from set.md")
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable Python assertions")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        if args.guide:
            doc = (HERE / "set.md").read_text(encoding="utf-8")
            blocks = re.findall(r"^```c\n(#ifndef TMR_DRIVE_SET_H\n.*?)^```$", doc, re.M | re.S)
            if len(blocks) != 1:
                parser.error("missing or ambiguous drive_set.h block")
            (tmp / HEADER).write_text(blocks[0], encoding="utf-8")
        elif not (SHARED / HEADER).is_file():
            parser.error(f"missing saved header {SHARED / HEADER}")
        for options in ([], ["-fshort-enums"]):
            exe = tmp / "set_host"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            "-O2", *options, "-DTMR_TRACK183_ENABLED=1", "-I", tmp, "-I", SHARED,
                            HERE / "set_host.c", "-o", exe], check=True)
            print("C11", *options, check(exe), "SET frames, invalid fields and buffer boundaries passed")
        print("Checked:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
