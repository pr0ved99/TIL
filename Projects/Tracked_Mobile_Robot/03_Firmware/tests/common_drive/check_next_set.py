"""Exercise ESP32 SET preparation and STM32 timing together on simulated PC clocks."""
import argparse
from itertools import groupby
from pathlib import Path
import re
import subprocess
import tempfile

from check_begin import BODIES, encode
from check_set_timing import session
from check_target_order import HERE, LOG, SHARED, rows
from check_wire_common import run
from check_wire_rx import SAMPLE


def cases():
    data = rows(LOG / "2026-12-30_common_drive/targets.csv")
    routes = {name: list(group) for name, group in groupby(data, key=lambda r: r["case"])}
    assert sum(map(len, routes.values())) == 337
    for owner in ("B", "R"):
        for back, forward in ((0, 0), (12, 9)):
            for route in routes.values():
                yield route, owner, back, forward, 0
    route = routes["cancel100"]
    stop = next(i for i, row in enumerate(route) if row["seq"] == "115")
    for back, forward, delay in ((0, 0, 67), (0, 0, 68), (12, 9, 46), (12, 9, 47)):
        yield route[:stop + 1], "R", back, forward, delay


def check(tmp, flags):
    data = bytearray()
    expected = []
    basic = boundaries = 0
    for route, owner, back, forward, delay in cases():
        data.extend(encode(BODIES[0].replace(",R,", f",{owner},")))
        data.extend(f"{back}\n".encode("ascii"))
        reference = session(route, owner, back, forward, delay)
        for row, (entry, result) in zip(route, reference, strict=True):
            send = int(row["ms"]) + back
            now = send + forward + (delay if row["seq"] == "115" else 0)
            wait = 200 - int(row["remaining_ms"])
            event = int(row["phase0"] == "APPLIED")
            data.extend(f"{send} {now} {row['seq']} {wait} {row['left_cps']} "
                        f"{row['right_cps']} {event}\n".encode("ascii"))
            wire = entry.split(b" ", 2)[2]
            expected.append(result.split()[-1].encode("ascii") + b" " + wire)
        if delay:
            boundaries += 1
            assert expected[-1].startswith(b"EXPIRED " if delay in (68, 47) else b"101 ")
        else:
            basic += len(route)
    assert (basic, boundaries) == (1348, 4)
    actual = run(tmp, "next_set", flags, data).splitlines(keepends=True)
    for i, (want, got) in enumerate(zip(expected, actual, strict=True)):
        assert want == got, (i, want, got)
    print("C11", *flags, basic, "SET lines and STM deadlines,", boundaries,
          "boundary sessions, pending, rollover, expiry and E after A OK")


def prepare(tmp, guide):
    for part in ("feedback_history", "next_set"):
        header = f"drive_{part}.h"
        if guide:
            doc = (HERE / f"{part}.md").read_text(encoding="utf-8")
            code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_\w+_H\n.*?)^```$", doc, re.M | re.S)
            (tmp / header).write_text(code, encoding="utf-8")
            if part == "next_set":
                assert SAMPLE.decode("ascii") in doc
        elif not (SHARED / header).is_file():
            raise FileNotFoundError(SHARED / header)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="use guide blocks 8 and 9")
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
                        "-fsyntax-only", HERE / "next_set_host.c"], check=True)
        for flags in ([], ["-fshort-enums"]):
            check(tmp, flags)
        print("Checked:", "guides 8/9, saved matching and timing" if args.guide else "saved headers")


if __name__ == "__main__":
    main()
