"""Offline DV1 design worksheet. No device access, drive permission or firmware imports."""
import binascii
import csv
from itertools import groupby
from pathlib import Path
import re

LOG = Path(__file__).resolve().parents[3] / "assets/logs/sensor_design/2026-12-30_common_drive"
BAUD = 115200
LIMIT = 127  # Total wire bytes, including LF. One more byte for snprintf's NUL.
ID = "0000000B,00000016,00000001"  # Independent examples, not live identities.
SET = re.compile(
    rb"SET,DV1,([BR]),([0-9A-F]{8}),([0-9A-F]{8}),([0-9A-F]{8}),([0-9A-F]{8}),"
    rb"([0-9A-F]{8}),([0-9]{3}),([+-][0-9]{4}),([+-][0-9]{4}),([0-9A-F]{8}),([0-9]{3})"
)


def checksum(body):
    return f"{binascii.crc_hqx(body, 0xffff):04X}".encode("ascii")


def frame(name, tx, payload, owner="R"):
    body = f"{name},DV1,{owner},{ID},{tx:08X},{payload}".encode("ascii")
    line = body + b"," + checksum(body) + b"\n"
    if len(line) > LIMIT:
        raise ValueError("line too long")
    return line


def decode_set(line):
    """Check field encoding only. Session, sequencing and clocks need receiver state."""
    body, sep, tail = line.rpartition(b",")
    match = SET.fullmatch(body)
    if len(line) > LIMIT or not sep or tail != checksum(body) + b"\n" or not match:
        raise ValueError("invalid SET format or CRC")
    owner, esp, stm, session, tx, seq, budget, left, right, ref, hold = match.groups()
    numbers = tuple(int(x, 16) for x in (esp, stm, session, tx, seq, ref))
    if (not all(numbers) or not 1 <= int(budget) <= 200 or int(hold) >= 200 or
            b"-0000" in (left, right) or max(abs(int(left)), abs(int(right))) > 8000):
        raise ValueError("invalid SET field")
    return owner.decode(), numbers, int(budget), int(left), int(right), int(hold)


def examples():
    axis = "150,180,100,200,150"
    begin = frame("BEGIN", 100, f"00000001,G,I,{axis},{axis},250,00,AUT,AUT")
    target = frame("SET", 102, "00000002,167,+0492,+0500,00000002,061")
    end = frame("END", 103, "CANCEL")
    ack_crc = end[-5:-1].decode()
    ack = frame("FEEDBACK", 103, f"A,{ack_crc},00000005,00000002,00000001,OUTPUT_OFF,CANCEL")
    stopped = frame("FEEDBACK", 103, f"E,{ack_crc},00000006,00000002,00000001,STOPPED,CANCEL")
    set_crc = target[-5:-1].decode()
    longest = frame("FEEDBACK", 102, f"E,{set_crc},00000005,00000002,00000001,OUTPUT_OFF,TARGET_EXPIRED")
    sizes = [len(x) for x in (begin, target, frame("END", 103, "SOURCE_LOST"), longest)]
    assert checksum(b"123456789") == b"29B1"
    assert sizes == [121, 89, 63, 116]
    assert decode_set(target)[3:5] == (492, 500)
    for line in (begin, target, end, ack, stopped):
        print(line.decode().rstrip())
    print("max bytes", sizes, "line ms", [round(n * 10000 / BAUD, 3) for n in sizes])
    print("SET + longest FEEDBACK, wire only: %.3f ms" % ((sizes[1] + sizes[3]) * 10000 / BAUD))
    return target


def check_cases(sample):
    for left, right in [(500, 497), (0, 0), (0, -1), (8000, -8000), (-8000, 8000)]:
        line = frame("SET", 101, f"00000001,001,{left:+05d},{right:+05d},00000001,000")
        assert decode_set(line)[3:5] == (left, right)
    invalid = [sample.replace(b"+0492", b"+0493"), sample[:-1], sample + b"\n",
               sample.replace(b"\n", b"\r\n"), b"x" * 128 + b"\n"]
    for fields in ("00000001,201,+0000,+0000", "00000001,000,+0000,+0000",
                   "00000001,100,+8001,+0000", "00000001,100,-0000,+0000",
                   "00000000,100,+0000,+0000", "00000001,100,+000,+0000"):
        invalid.append(frame("SET", 101, fields + ",00000001,000"))
    for line in invalid:
        try:
            decode_set(line)
        except ValueError:
            continue
        raise AssertionError(line)
    print(f"additional pairs 5, malformed frames rejected {len(invalid)}")


def replay():
    # Preserve the CSV budget to isolate formatting. ACK numbers and hold are synthetic.
    with (LOG / "targets.csv").open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    count = 0
    margins = []
    for case, group in groupby(rows, key=lambda row: row["case"]):
        previous = None
        for index, row in enumerate(group, 1):
            seq, ms, left, right, budget = (int(row[k]) for k in
                                           ("seq", "ms", "left_cps", "right_cps", "remaining_ms"))
            tx = 100 + index
            payload = f"{seq:08X},{budget:03d},{left:+05d},{right:+05d},{index:08X},000"
            for owner in ("R", "B"):
                packet = frame("SET", tx, payload, owner)
                assert len(packet) == 89
                assert decode_set(packet) == (owner, (11, 22, 1, tx, seq, index), budget, left, right, 0)
            if previous:
                prev_seq, prev_ms, prev_budget = previous
                margins.append((prev_budget - (ms - prev_ms), case, prev_seq, seq))
            previous = seq, ms, budget
            count += 1
    assert count == 337 and min(margins) == (68, "cancel100", 113, 115)
    print(f"{count} pairs per owner, {len(margins)} gaps, earliest equality (ms, case, seq, next)", min(margins))


if __name__ == "__main__":
    check_cases(examples())
    replay()
