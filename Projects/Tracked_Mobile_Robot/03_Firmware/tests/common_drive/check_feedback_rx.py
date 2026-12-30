"""Check DV1 FEEDBACK decoding against the C sender and independent host vectors."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from check_begin import HERE, SHARED, encode
import check_feedback_wire as tx
from check_wire_common import run
from check_wire_rx import SAMPLE

HEADER = "drive_feedback_rx.h"


def records(rows):
    return b"".join(bytes([len(row)]) + row for row in rows)


def edit(line, changes):
    fields = line[:-6].decode("ascii").split(",")
    for index, value in changes.items():
        fields[index] = value
    return encode(",".join(fields))


def field_errors(begin, cancel):
    # Preserve the outer CRC, size and field count. Only the decoder can reject these.
    parts = cancel[:-6].decode("ascii").split(",")
    for index in (3, 4, 5, 6, 9, 10, 11):
        yield edit(cancel, {index: "0000000G"})
        if index < 10:
            yield edit(cancel, {index: "00000000"})
        yield edit(cancel, {index: parts[index][:-1], index+1: parts[index][-1] + parts[index+1]})
    for changes in ({7: "X"}, {7: "AA", 8: "0E7"}, {8: "0G00"}, {8: "10E", 9: "700000005"},
                    {12: "OUTPUT_OF"}, {12: "STOPPEDX"}, {13: "CANCELX"}, {13: "CANCE"},
                    {11: "00000003"}, {12: "NONE", 13: "NONE"}, {12: "ACCEPTED"},
                    {12: "APPLIED", 13: "NONE"}, {12: "APPLIED", 11: "00000002"},
                    {13: "NONE"}, {12: "STOPPED", 13: "NONE"},
                    {11: "00000002", 12: "ACCEPTED", 13: "NONE"}):
        yield edit(cancel, changes)
    for changes in ({7: "E"}, {12: "APPLIED"}, {12: "ACCEPTED"}, {12: "OUTPUT_OFF"},
                    {12: "STOPPED"}, {13: "FAULT"}):
        yield edit(begin, changes)


def other_errors(sample):
    for cut in range(len(sample)):
        yield sample[:cut]
    for changes in ({1: "DV2"}, {2: "X"}, {12: "STOP\0PED"}, {13: "CAN,EL"}, {13: "cancel"}):
        yield edit(sample, changes)
    yield sample.replace(b"10E7", b"10E8")  # Damaged body, original outer CRC.
    yield sample[:-5] + b"0000\n"
    yield sample[:-1] + b"\r\n"
    yield sample + b"\0"
    yield sample + sample
    yield SAMPLE  # Valid SET, wrong message kind.


def expected(line):
    _, _, owner, esp, stm, session, request, kind, crc, reply, accepted, applied, state, reason = (
        line[:-6].decode("ascii").split(","))
    ids = [str(int(s, 16)) for s in (esp, stm, session, request)]
    seqs = [str(int(s, 16)) for s in (reply, accepted, applied)]
    stopped = int(state == "STOPPED" and reason != "NONE")
    return " ".join([owner, *ids, kind, crc, *seqs, str(tx.STATES.index(state)),
                     str(tx.REASONS.index(reason)), str(stopped)]).encode("ascii")


def check(tmp, flags):
    vectors = [*tx.examples(), *tx.replay()]
    inputs = "".join(row for row, _ in vectors).encode("ascii")
    valid = run(tmp, "feedback_wire", flags, inputs).splitlines(keepends=True)
    assert len(valid) == 1237 and valid == [line for _, line in vectors]
    assert any(b",00000082,00000080,STOPPED,CANCEL," in line for line in valid)
    fields = list(field_errors(valid[0], valid[1]))
    envelopes = run(tmp, "wire_rx", flags, records(fields)).splitlines()
    assert len(envelopes) == len(fields) and all(s.startswith(b"FEEDBACK ") for s in envelopes)
    bad = fields + list(other_errors(valid[1]))
    assert len(set(bad)) == len(bad) and set(bad).isdisjoint(valid)

    # The sender examples all use the same boot IDs and session. Vary those too.
    boundary = edit(valid[2], {3: "FFFFFFFF", 4: "00000001", 5: "80000000"})
    cases = [(line, expected(line)) for line in valid + [boundary]]
    cases.extend((line, b"INVALID") for line in bad)
    cases.append((valid[2], expected(valid[2])))
    results = run(tmp, "feedback_rx", flags, records(line for line, _ in cases)).splitlines()
    for (line, wanted), actual in zip(cases, results, strict=True):
        if actual != wanted:
            raise AssertionError(f"{line!r}: expected {wanted!r}, got {actual!r}")
    print("C11", *flags, len(valid), "FEEDBACK frames, 1 identity boundary,", len(bad),
          "rejected including", len(fields), "field errors, stop reports and recovery OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="compile the block from feedback_rx.md")
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable Python assertions")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        if args.guide:
            doc = (HERE / "feedback_rx.md").read_text(encoding="utf-8")
            code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_FEEDBACK_RX_H\n.*?)^```$", doc, re.M | re.S)
            assert all(line.decode("ascii") in doc for _, line in list(tx.examples())[1:3])
            (tmp / HEADER).write_text(code, encoding="utf-8")
        elif not (SHARED / HEADER).is_file():
            parser.error(f"missing saved header {SHARED / HEADER}")
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-DTMR_TRACK183_ENABLED=0", "-I", tmp, "-I", SHARED,
                        "-fsyntax-only", HERE / "feedback_rx_host.c"], check=True)
        for flags in ([], ["-fshort-enums"]):
            check(tmp, flags)
        print("Checked:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
