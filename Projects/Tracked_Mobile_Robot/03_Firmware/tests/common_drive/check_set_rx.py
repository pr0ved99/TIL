"""Compare the C DV1 SET decoder with Python using the two guides or saved headers."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from check_wire_common import HERE, MESSAGES, SHARED, run, sender_inputs
from check_wire_rx import SAMPLE, corruptions, with_crc
from drive_wire import decode_set, frame


def field_errors():
    # Keep length, field count and CRC correct. Reject these in the SET decoder.
    parts = SAMPLE[:-6].split(b",")
    wrong = {i: (b"00000000", b"0000000G") for i in (3, 4, 5, 6, 7, 11)}
    wrong[8] = (b"000", b"201", b"1A7", b"+10")
    wrong[12] = (b"200", b"999", b"06F", b"-01")
    wrong[9] = wrong[10] = (b"-0000", b"+8001", b"-8001", b"00492", b"+01A3", b"++001")
    for i, invalid in wrong.items():
        for value in invalid:
            yield with_crc(b",".join(parts[:i] + [value] + parts[i+1:]))
    # Move a comma without changing the overall width or creating empty fields.
    for i in range(3, len(parts) - 1):
        joined = parts[i][:-1] + b"," + parts[i][-1:] + parts[i+1]
        yield with_crc(b",".join(parts[:i] + [joined] + parts[i+2:]))


def expected(line):
    try:
        owner, numbers, budget, left, right, hold = decode_set(line)
    except ValueError:
        return b"INVALID"
    fields = (owner, *numbers, budget, left, right, hold, line[-5:-1].decode("ascii"))
    return " ".join(map(str, fields)).encode("ascii")


def check(tmp, flags, inputs):
    sent = run(tmp, "set", flags, inputs["set"]).splitlines(keepends=True)
    assert len(sent) == MESSAGES["set"] and SAMPLE in sent
    valid = sent + [
        frame("SET", 102, "00000A59,167,+0492,+0500,00000002,061"),
        with_crc(b"SET,DV1,B,FFFFFFFF,80000000,ABCDEF01,FFFFFFFE,FFFFFFFF,200,-8000,+8000,FFFFFFFF,199"),
    ]
    assert valid[-2].endswith(b",0000\n")
    assert all(expected(line) != b"INVALID" for line in valid)
    malformed = list(field_errors())
    assert all(len(line) == len(SAMPLE) and line.count(b",") == SAMPLE.count(b",")
               and with_crc(line[:-6]) == line for line in malformed)
    field_data = b"".join(bytes([len(row)]) + row for row in malformed)
    framed = run(tmp, "wire_rx", flags, field_data).splitlines()
    assert len(framed) == len(malformed) and all(row.startswith(b"SET 83 ") for row in framed)
    bad = list(dict.fromkeys([*malformed, *corruptions(), frame("END", 103, "CANCEL")]))
    assert all(expected(line) == b"INVALID" for line in bad)
    rows = valid + bad + [SAMPLE]
    data = b"".join(bytes([len(line)]) + line for line in rows)
    results = run(tmp, "set_rx", flags, data).splitlines()
    for line, actual in zip(rows, results, strict=True):
        wanted = expected(line)
        if actual != wanted:
            raise AssertionError(f"{line!r}: expected {wanted!r}, got {actual!r}")
    print("C11", *flags, len(sent), "sender frames + 2 boundaries,",
          len(bad), "rejected including", len(malformed), "field errors, recovery OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="compile both Markdown examples")
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable Python assertions")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        for name in ("wire_rx", "set_rx"):
            header = f"drive_{name}.h"
            if args.guide:
                doc = (HERE / f"{name}.md").read_text(encoding="utf-8")
                code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_\w+_H\n.*?)^```$", doc, re.M | re.S)
                assert SAMPLE.decode("ascii") in doc
                (tmp / header).write_text(code, encoding="utf-8")
            elif not (SHARED / header).is_file():
                parser.error(f"missing saved header {SHARED / header}")
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-DTMR_TRACK183_ENABLED=0", "-I", tmp, "-I", SHARED,
                        "-fsyntax-only", HERE / "set_rx_host.c"], check=True)
        inputs = sender_inputs()
        for flags in ([], ["-fshort-enums"]):
            check(tmp, flags, inputs)
        print("Checked:", "both guides only" if args.guide else SHARED)


if __name__ == "__main__":
    main()
