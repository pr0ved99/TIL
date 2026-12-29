"""Host checks for DV1 FEEDBACK. The serial link and motor outputs are never opened."""
import argparse
from itertools import groupby
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from check_target_order import HERE, LOG, SHARED, rows

sys.path.insert(0, str(HERE.parents[2] / "05_ROS2_Integration/bench/nav2_first_goal"))
from drive_wire import frame

HEADER = "drive_feedback_wire.h"
STATES = "NONE ACCEPTED APPLIED OUTPUT_OFF STOPPED".split()
REASONS = ("NONE RELEASE CANCEL COMPLETE TIME_LIMIT TARGET_EXPIRED SOURCE_LOST "
           "UART_TIMEOUT ESTOP FAULT").split()


def vector(owner, tx, kind, crc, reply, accepted, applied, state, reason="NONE", *, base=100):
    fields = (owner, base, tx, kind, crc, reply, accepted, applied,
              STATES.index(state), REASONS.index(reason))
    payload = f"{kind},{crc},{reply:08X},{accepted:08X},{applied:08X},{state},{reason}"
    return " ".join(map(str, fields)) + "\n", frame("FEEDBACK", tx, payload, owner)


def replay():
    """Reuse recorded PC selections. UART identities, ACKs and CRCs are synthetic."""
    data = rows(LOG / "2026-12-30_common_drive/targets.csv")
    assert len(data) == 337 and sum(row["phase0"] == "APPLIED" for row in data) == 272
    for owner in ("B", "R"):
        for case, group in groupby(data, key=lambda row: row["case"]):
            # Independent examples. BEGIN has ACK 1. Only A advances the SET reference.
            reply = ack = 1
            applied = 0
            for row in group:
                tx, seq = 100 + int(row["number"]), int(row["seq"])
                left, right = int(row["left_cps"]), int(row["right_cps"])
                payload = (f"{seq:08X},{int(row['remaining_ms']):03d},{left:+05d},"
                           f"{right:+05d},{ack:08X},000")
                crc = frame("SET", tx, payload, owner)[-5:-1].decode()
                reply += 1
                ack = reply
                yield vector(owner, tx, "A", crc, reply, seq, applied, "ACCEPTED")
                if row["phase0"] == "APPLIED":
                    applied = seq
                    reply += 1
                    yield vector(owner, tx, "E", crc, reply, seq, applied, "APPLIED")
            if case == "cancel100":
                assert (seq, applied) == (130, 128)
                crc = frame("END", tx + 1, "CANCEL", owner)[-5:-1].decode()
                yield vector(owner, tx + 1, "A", crc, reply + 1, seq, applied, "OUTPUT_OFF", "CANCEL")
                yield vector(owner, tx + 1, "E", crc, reply + 2, seq, applied, "STOPPED", "CANCEL")


def examples():
    yield vector("R", 100, "A", "B3B8", 1, 0, 0, "NONE")
    yield vector("R", 103, "A", "10E7", 5, 2, 1, "OUTPUT_OFF", "CANCEL")
    yield vector("R", 103, "E", "10E7", 6, 2, 1, "STOPPED", "CANCEL")
    # SET(0, 0) has applied the target but the session remains open.
    crc = frame("SET", 101, "00000001,200,+0000,+0000,00000001,000", "B")[-5:-1].decode()
    yield vector("B", 101, "A", crc, 2, 1, 1, "OUTPUT_OFF")
    yield vector("B", 101, "E", crc, 3, 1, 1, "STOPPED")
    for reason in ("RELEASE", "COMPLETE", "SOURCE_LOST"):
        crc = frame("END", 101, reason, "B")[-5:-1].decode()
        yield vector("B", 101, "A", crc, 2, 0, 0, "OUTPUT_OFF", reason)
    for reason in ("TIME_LIMIT", "TARGET_EXPIRED", "UART_TIMEOUT", "ESTOP", "FAULT"):
        yield vector("R", 102, "E", "E249", 5, 2, 1, "OUTPUT_OFF", reason)
    yield vector("R", 100, "E", "B3B8", 2, 0, 0, "OUTPUT_OFF", "TARGET_EXPIRED")
    # Field boundaries, not a request replay. Request CRC 0000 is representable.
    yield vector("B", 0xFFFFFFFE, "E", "0000", 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFE,
                 "STOPPED", "FAULT", base=0xFFFFF000)


def check(exe):
    cases = list(examples()) + list(replay())
    assert cases[1][1].endswith(b",B62D\n") and cases[2][1].endswith(b",9121\n")
    assert max(len(line) for _, line in cases) == 116
    inputs = "".join(row for row, _ in cases).encode("ascii")
    output = subprocess.check_output([exe], input=inputs)
    for (_, expected), actual in zip(cases, output.splitlines(keepends=True), strict=True):
        assert expected == actual, (expected, actual)
    return len(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="compile the block from feedback_wire.md")
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable Python assertions")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        if args.guide:
            doc = (HERE / "feedback_wire.md").read_text(encoding="utf-8")
            blocks = re.findall(r"^```c\n(#ifndef TMR_DRIVE_FEEDBACK_WIRE_H\n.*?)^```$", doc, re.M | re.S)
            if len(blocks) != 1 or any(line.decode() not in doc for _, line in list(examples())[1:3]):
                parser.error("missing or inconsistent FEEDBACK guide")
            (tmp / HEADER).write_text(blocks[0], encoding="utf-8")
        elif not (SHARED / HEADER).is_file():
            parser.error(f"missing saved header {SHARED / HEADER}")
        for options in ([], ["-fshort-enums"]):
            exe = tmp / "feedback_wire_host"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            "-O2", *options, "-DTMR_TRACK183_ENABLED=1", "-I", tmp, "-I", SHARED,
                            HERE / "feedback_wire_host.c", "-o", exe], check=True)
            print("C11", *options, check(exe), "FEEDBACK frames, invalid fields and buffers passed")
        print("Checked:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
