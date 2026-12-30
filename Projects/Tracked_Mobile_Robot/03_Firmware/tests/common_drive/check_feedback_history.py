"""Check how DV1 replies affect the last ACK reference, using simulated ESP32 times."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from check_begin import HERE, SHARED
import check_feedback_match as match
import check_feedback_wire as tx
from check_wire_common import run


def timed(cases):
    for i, (line, expected) in enumerate(cases):
        yield line, expected, (i * 17) & 0xffffffff


def cancellation():
    # Use the real request bytes from the earlier fixture, not keys copied from a reply.
    times = iter((0, 710, 815, 900, 1000, 1260))
    for line, expected in match.scenarios():
        if expected and expected.startswith("-"):
            continue
        if expected == "E 6 5 0":
            yield line[:-1], "- 5 5 0", 1100
            yield line[:-5] + b"0000\n", "- 5 5 0", 1200
            yield line, expected, next(times)
            yield line, "- 6 5 0", 1300
            return
        yield line, expected, (next(times) if expected else 0)
    raise AssertionError("missing cancellation example")


def fixture(cases):
    data = bytearray()
    expected = []
    for line, result, now in cases:
        if result is None:
            fields = line.split(b",")
            if fields[0] == b"BEGIN":
                owner = fields[2].decode("ascii")
                ack_ms = 0
                report = "0 0 0 0"
            else:
                owner = "P"
            pending_crc = int(line[-5:-1], 16)
            data.extend(f"{owner}{int(fields[6], 16)} {pending_crc}:".encode("ascii"))
            continue
        data.extend(f"F{now} {len(line)}:".encode("ascii") + line)
        if result.startswith("A"):
            pending_crc = 0
            ack_ms = now
        if not result.startswith("-"):
            fields = line[:-6].decode("ascii").split(",")
            report = (f"{int(fields[10], 16)} {int(fields[11], 16)} "
                      f"{tx.STATES.index(fields[12])} {tx.REASONS.index(fields[13])}")
        expected.append(f"{result} {pending_crc:04X} {ack_ms} {report}")
    return bytes(data), expected


def check(tmp, flags):
    replay = fixture(timed(match.replay()))
    cases = fixture(timed(match.scenarios()))
    example = fixture(cancellation())
    assert [len(results) for _, results in (replay, cases, example)] == [1228, 44, 9]
    assert example[1][-5:] == [
        "A 5 5 0 0000 1000 2 1 3 2",
        "- 5 5 0 0000 1000 2 1 3 2",
        "- 5 5 0 0000 1000 2 1 3 2",
        "E 6 5 0 0000 1000 2 1 4 2",
        "- 6 5 0 0000 1000 2 1 4 2",
    ]
    data = replay[0] + cases[0] + example[0]
    expected = replay[1] + cases[1] + example[1]
    actual = run(tmp, "feedback_history", flags, data).decode("ascii").splitlines()
    for i, (want, got) in enumerate(zip(expected, actual, strict=True)):
        assert want == got, (i, want, got)
    print("C11", *flags, "1228 replay + 44 scenario + 9 cancellation replies: history OK")


def prepare(tmp, guide):
    for part in ("feedback_match", "feedback_history"):
        header = f"drive_{part}.h"
        if guide:
            doc = (HERE / f"{part}.md").read_text(encoding="utf-8")
            code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_\w+_H\n.*?)^```$", doc, re.M | re.S)
            (tmp / header).write_text(code, encoding="utf-8")
        elif not (SHARED / header).is_file():
            raise FileNotFoundError(SHARED / header)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="use guide blocks 6 and 8")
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
                        "-fsyntax-only", HERE / "feedback_history_host.c"], check=True)
        for flags in ([], ["-fshort-enums"]):
            check(tmp, flags)
        print("Checked:", "guides 6/8, saved decoder" if args.guide else "saved headers")


if __name__ == "__main__":
    main()
