"""Check DV1 receive framing against saved C senders. Never open a serial device."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from check_wire_common import HERE, MESSAGES, SHARED, run, sender_inputs
from drive_wire import checksum, decode_set, frame

HEADER = "drive_wire_rx.h"
SAMPLE = frame("SET", 102, "00000002,167,+0492,+0500,00000002,061")
INVALID = b"INVALID 0 0000"


def with_crc(body):
    return body + b"," + checksum(body) + b"\n"


def expected(line):
    body = line[:-6]
    assert with_crc(body) == line
    return b"%s %d %s" % (body.split(b",", 1)[0], len(body), checksum(body))


def corruptions():
    # Every possible cut and every single-bit change of the documented SET.
    for i in range(len(SAMPLE)):
        yield SAMPLE[:i]
        for bit in range(8):
            yield SAMPLE[:i] + bytes([SAMPLE[i] ^ (1 << bit)]) + SAMPLE[i+1:]
    yield SAMPLE + b"\0"
    yield SAMPLE + b"\n"
    yield SAMPLE[:-1] + b"\r\n"
    yield SAMPLE + SAMPLE
    yield with_crc(SAMPLE[:-6].replace(b"+0492", b"+0493")).replace(b"D7FA", b"d7fa")
    yield SAMPLE.replace(b"E249", b"0000")
    yield SAMPLE.replace(b",E249", b";E249")

    # Correct CRC on malformed bodies tests the envelope independently of the checksum.
    body = SAMPLE[:-6]
    for old, new in [(b"SET", b"GET"), (b"DV1", b"TX1"), (b"R,", b"X,"),
                     (b"R,0", b"BR,"), (b"167", b"1,7"), (b"167,", b"1670"),
                     (b",167,", b",,167"), (b"061", b"06,"), (b"167", b"16"),
                     (b"167", b"0167")]:
        assert old in body
        yield with_crc(body.replace(old, new, 1))
    for c in (b"\0", b"\r", b"\n", b"\t", b" ", b"\xff", b"a", b"."):
        yield with_crc(body.replace(b"167", b"1" + c + b"7"))
    end = frame("END", 103, "CANCEL")[:-6]
    yield with_crc(end[:-1])
    yield with_crc(end + b"X" * 6)
    yield with_crc(end + b",X")
    feedback = frame("FEEDBACK", 100, "A,B3B8,00000001,00000000,00000000,NONE,NONE")[:-6]
    yield with_crc(feedback[:-1])
    for size in (117, 127, 128, 129, 255):
        yield with_crc(feedback + b"X" * (size - len(feedback) - 6))


def check(directory, flags, inputs):
    sent = []
    for name, count in MESSAGES.items():
        lines = run(directory, name, flags, inputs.get(name, b"")).splitlines(keepends=True)
        prefix = name.split("_")[0].upper().encode() + b","
        assert len(lines) == count and all(s.startswith(prefix) for s in lines)
        sent.extend(lines)
    assert sum(map(len, sent)) == 189757

    valid = [SAMPLE, frame("SET", 102, "00000A59,167,+0492,+0500,00000002,061")]
    assert valid[1].endswith(b",0000\n")
    # These pass the frame check but must be rejected when the SET fields are decoded.
    field_errors = [with_crc(SAMPLE[:-6].replace(b"+0492", value))
                    for value in (b"+8001", b"-0000")]
    for row in field_errors:
        try:
            decode_set(row)
        except ValueError:
            continue
        raise AssertionError(f"SET field check accepted {row!r}")

    bad = list(dict.fromkeys(corruptions()))
    cases = [(line, expected(line)) for line in sent + valid + field_errors]
    cases.extend((line, INVALID) for line in bad)
    cases.append((SAMPLE, expected(SAMPLE)))  # No stale failure after a bad line.
    data = b"".join(bytes([len(line)]) + line for line, _ in cases)
    results = run(directory, "wire_rx", flags, data).splitlines()
    for (line, wanted), actual in zip(cases, results, strict=True):
        if wanted != actual:
            raise AssertionError(f"{line!r}: expected {wanted!r}, got {actual!r}")
    print("C11", *flags, len(sent), "sender frames,", len(bad), "rejected,",
          "example + zero CRC + 2 field boundaries + recovery OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="read the C block in wire_rx.md")
    args = parser.parse_args()
    inputs = sender_inputs()
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        if args.guide:
            doc = (HERE / "wire_rx.md").read_text(encoding="utf-8")
            code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_WIRE_RX_H\n.*?)^```$", doc, re.M | re.S)
            assert SAMPLE.decode("ascii") in doc
            (tmp / HEADER).write_text(code, encoding="utf-8")
        elif not (SHARED / HEADER).is_file():
            parser.error(f"missing saved header {SHARED / HEADER}")
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-DTMR_TRACK183_ENABLED=0", "-I", tmp, "-I", SHARED,
                        "-fsyntax-only", HERE / "wire_rx_host.c"], check=True)
        for flags in ([], ["-fshort-enums"]):
            check(tmp, flags, inputs)
        print("Checked:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
