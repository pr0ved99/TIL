"""Check the DV1 END decoder with the saved C transmitter and known PC records."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from check_begin import HERE, SHARED, encode
from check_end import examples
from check_wire_common import run
from check_wire_rx import SAMPLE

HEADER = "drive_end_rx.h"


def records(rows):
    return b"".join(bytes([len(row)]) + row for row in rows)


def field_errors():
    # Keep CRC, length and field count valid so the END decoder must reject the line.
    parts = examples()[5][:-6].decode("ascii").split(",")
    for index in range(3, 7):
        for text in ("00000000", "0000000G"):
            yield encode(",".join(parts[:index] + [text] + parts[index+1:]))
        shifted = parts.copy()
        shifted[index+1] = shifted[index][-1] + shifted[index+1]
        shifted[index] = shifted[index][:-1]
        yield encode(",".join(shifted))
    for text in ("CANCELX", "XCANCEL", "RELEASED", "COMPLET", "SOURCE_LOS", "TIME_LIMIT"):
        yield encode(",".join(parts[:-1] + [text]))


def other_errors(sample):
    body = sample[:-6].decode("ascii")
    for cut in range(len(sample)):
        yield sample[:cut]
    for reason in ("NONE", "ESTOP", "FAULT", "TARGET_EXPIRED", "UART_TIMEOUT"):
        yield encode(body.replace("CANCEL", reason))
    for old, new in ((",R,", ",X,"), ("DV1", "DV2"), ("CANCEL", "cancel"),
                     ("CANCEL", "CAN\0EL"), ("CANCEL", "CAN,EL")):
        yield encode(body.replace(old, new))
    yield sample.replace(b"10E7", b"10E8")
    yield sample[:-1] + b"\r\n"
    yield sample + b"\0"
    yield sample + sample
    yield SAMPLE  # Valid SET, wrong message kind.


def expected(row):
    _, _, owner, esp, stm, session, tx, reason, crc = row.decode("ascii").rstrip("\n").split(",")
    numbers = [str(int(text, 16)) for text in (esp, stm, session, tx)]
    return " ".join([owner, *numbers, reason, crc]).encode("ascii")


def check(tmp, flags):
    valid = run(tmp, "end", flags).splitlines(keepends=True)
    assert valid == examples()
    fields = list(field_errors())
    envelopes = run(tmp, "wire_rx", flags, records(fields)).splitlines()
    assert len(envelopes) == len(fields) and all(s.startswith(b"END ") for s in envelopes)
    bad = fields + list(other_errors(valid[5]))
    assert len(set(valid + bad)) == len(valid + bad)
    cases = [(row, expected(row)) for row in valid]
    cases.extend((row, b"INVALID") for row in bad)
    cases.append((valid[5], expected(valid[5])))
    results = run(tmp, "end_rx", flags, records(row for row, _ in cases)).splitlines()
    for (row, wanted), actual in zip(cases, results, strict=True):
        if actual != wanted:
            raise AssertionError(f"{row!r}: expected {wanted!r}, got {actual!r}")
    print("C11", *flags, len(valid), "END frames,", len(bad), "rejected including",
          len(fields), "field errors, recovery and simulated cancellation replies OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="compile the block from end_rx.md")
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable Python assertions")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        if args.guide:
            doc = (HERE / "end_rx.md").read_text(encoding="utf-8")
            code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_END_RX_H\n.*?)^```$", doc, re.M | re.S)
            assert examples()[5].decode("ascii") in doc
            (tmp / HEADER).write_text(code, encoding="utf-8")
        elif not (SHARED / HEADER).is_file():
            parser.error(f"missing saved header {SHARED / HEADER}")
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-DTMR_TRACK183_ENABLED=0", "-I", tmp, "-I", SHARED,
                        "-fsyntax-only", HERE / "end_rx_host.c"], check=True)
        for flags in ([], ["-fshort-enums"]):
            check(tmp, flags)
        print("Checked:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
