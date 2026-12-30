"""Verify DV1 BEGIN decoding and canonical round trips on the PC."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from check_begin import BODIES, HERE, SHARED, encode
from check_wire_common import run


def edited(fields):
    parts = BODIES[0].split(",")
    for index, value in fields.items():
        parts[index] = value
    return encode(",".join(parts))


def boundary_frames():
    yield edited({14: "AUT", 19: "000", 22: "000", 23: "000"})
    yield edited({14: "000", 19: "AUT", 22: "900", 23: "900"})
    yield edited({14: "AUT", 19: "AUT"})
    yield edited({6: "00000001", 7: "FFFFFFFE", 20: "101", 21: "59"})
    for start in (10, 15):
        yield edited({start: "900", start+1: "001", start+4: "001"})
        yield edited({start: "001", start+1: "900", start+2: "300",
                      start+3: "500", start+4: "900"})


def field_errors():
    # Preserve the envelope and recalculate CRC so each error reaches the decoder.
    invalid = {i: ["00000000", "0000000G"] for i in range(3, 8)}
    invalid[6] += ["FFFFF001", "FFFFFFFF"]
    invalid.update({8: ["X"], 9: ["U", "P"], 20: ["099", "501", "25A"],
                    21: ["61", "0A"], 22: ["000", "AUX"], 23: ["900", "0U0"]})
    for start in (10, 15):
        for i, values in enumerate((["000", "901", "1A0"], ["000", "901", "00B"],
                                    ["301", "0-0"], ["501", "A00"], ["181", "AUX", "0A0"])):
            invalid[start+i] = values
    for i, choices in invalid.items():
        for value in choices:
            yield edited({i: value})
    yield edited({22: "901", 23: "000"})
    yield edited({22: "000", 23: "901"})
    parts = BODIES[0].split(",")
    for i in range(3, len(parts) - 1):
        if len(parts[i]) > 1:
            yield edited({i: parts[i][:-1], i+1: parts[i][-1] + parts[i+1]})


def records(lines):
    return b"".join(bytes([len(line)]) + line for line in lines)


def expected(line):
    parts = line[:-6].split(b",")
    return line[-5:-1] + b"".join(b" 1" if parts[i] == b"AUT" else b" 0" for i in (14, 19, 22))


def check(tmp, flags):
    sent = run(tmp, "begin", flags).splitlines(keepends=True)
    assert sent == [encode(body) for body in BODIES]
    valid = sent + list(boundary_frames())
    fields = list(field_errors())
    framed = run(tmp, "wire_rx", flags, records(fields)).splitlines()
    assert len(framed) == len(fields) and all(s.startswith(b"BEGIN 115 ") for s in framed)
    first = sent[0]
    bad = fields + [first[:i] for i in range(len(first))]
    bad += [first.replace(b"B3B8", b"B3B9"), first.replace(b",R,", b",X,"),
            first.replace(b"BEGIN", b"BE\0IN"), first[:-1] + b"\r\n", first + b"\0",
            edited({2: "X"}), edited({1: "DV2"})]
    assert len(set(valid + bad)) == len(valid + bad)
    cases = [(row, expected(row)) for row in valid]
    cases += [(row, b"INVALID") for row in bad]
    cases.append(cases[0])
    response = run(tmp, "begin_rx", flags, records(row for row, _ in cases)).splitlines()
    for (row, wanted), actual in zip(cases, response, strict=True):
        if actual != wanted:
            raise AssertionError(f"{row!r}: expected {wanted!r}, got {actual!r}")
    print("C11", *flags, len(valid), "round trips,", len(bad), "rejected including",
          len(fields), "field errors, recovery OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="use the BEGIN guide and saved SET decoder")
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable Python assertions")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        header = "drive_begin_rx.h"
        if args.guide:
            doc = (HERE / "begin_rx.md").read_text(encoding="utf-8")
            code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_BEGIN_RX_H\n.*?)^```$", doc, re.M | re.S)
            assert encode(BODIES[0]).decode("ascii") in doc
            (tmp / header).write_text(code, encoding="utf-8")
        elif not (SHARED / header).is_file():
            parser.error(f"missing saved header {SHARED / header}")
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-DTMR_TRACK183_ENABLED=0", "-I", tmp, "-I", SHARED,
                        "-fsyntax-only", HERE / "begin_rx_host.c"], check=True)
        for flags in ([], ["-fshort-enums"]):
            check(tmp, flags)
        print("Checked:", "BEGIN guide with saved SET and framing" if args.guide else SHARED)


if __name__ == "__main__":
    main()
