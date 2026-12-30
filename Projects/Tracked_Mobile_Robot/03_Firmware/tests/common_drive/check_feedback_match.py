"""Replay DV1 requests and replies on the host. No device access or clock estimates."""
import argparse
from itertools import groupby
from pathlib import Path
import re
import subprocess
import tempfile

from check_begin import BODIES, HERE, SHARED, encode
from check_feedback_rx import edit
import check_feedback_wire as tx
from check_wire_common import run
from drive_wire import frame

HEADERS = ("feedback_rx", "feedback_match")


def start(owner):
    begin = encode(BODIES[0].replace(",R,", f",{owner},"))
    ack = tx.vector(owner, 100, "A", begin[-5:-1].decode(), 1, 0, 0, "NONE")[1]
    return begin, ack


def replay():
    """Use the CSV to reconstruct the original requests, including their ACK references."""
    data = tx.rows(tx.LOG / "2026-12-30_common_drive/targets.csv")
    replies = iter(tx.replay())
    for owner in ("B", "R"):
        for case, group in groupby(data, key=lambda r: r["case"]):
            begin, first = start(owner)
            yield begin, None
            yield first, "A 1 1 0"
            ack = reply = 1
            for row in group:
                number, seq = int(row["number"]), int(row["seq"])
                payload = (f"{seq:08X},{int(row['remaining_ms']):03d},{int(row['left_cps']):+05d},"
                           f"{int(row['right_cps']):+05d},{ack:08X},000")
                yield frame("SET", 100 + number, payload, owner), None
                reply += 1
                ack = reply
                yield next(replies)[1], f"A {reply} {ack} 0"
                if row["phase0"] == "APPLIED":
                    reply += 1
                    yield next(replies)[1], f"E {reply} {ack} 0"
            if case == "cancel100":
                yield frame("END", 101 + number, "CANCEL", owner), None
                yield next(replies)[1], f"A {reply+1} {reply+1} 0"
                yield next(replies)[1], f"E {reply+2} {reply+1} 0"
    assert next(replies, None) is None


def scenarios():
    # All replies pass the decoder, even when their request or order is wrong.
    begin, first = start("R")
    yield begin, None
    for changes in ({2: "B"}, {3: "0000000C"}, {4: "00000017"}, {5: "00000002"},
                    {6: "00000065"}, {8: "0000"}, {9: "00000002"}):
        yield edit(first, changes), "- 0 0 100"
    yield first, "A 1 1 0"
    yield first, "- 1 1 0"
    yield edit(first, {9: "00000002"}), "- 1 1 0"

    set1 = frame("SET", 101, "00000001,200,+0391,+0418,00000001,000")
    set2 = frame("SET", 102, "00000002,167,+0492,+0500,00000002,061")
    crc = set1[-5:-1].decode()
    a2 = tx.vector("R", 101, "A", crc, 2, 1, 0, "ACCEPTED")[1]
    e3 = tx.vector("R", 101, "E", crc, 3, 1, 1, "APPLIED")[1]
    a4 = tx.vector("R", 102, "A", "E249", 4, 2, 1, "ACCEPTED")[1]
    yield a2, "- 1 1 0"  # No pending request.
    yield set1, None
    for changes in ({7: "E"}, {8: "0000"}, {6: "00000066"}, {9: "00000001"}):
        yield edit(a2, changes), "- 1 1 101"
    yield a2, "A 2 2 0"
    yield set2, None
    # E for SET 101 arrives while A for 102 is outstanding.
    for changes in ({6: "00000066", 8: "E249"}, {8: "0000"}, {6: "00000066"},
                    {10: "00000002", 11: "00000002"}):
        yield edit(e3, changes), "- 2 2 102"
    yield e3, "E 3 2 102"
    yield edit(e3, {9: "00000004"}), "- 3 2 102"  # Unchanged event.
    yield edit(a4, {11: "00000000"}), "- 3 2 102"
    yield a4, "A 4 4 0"
    yield e3, "- 4 4 0"

    # Published END example, then an attempted reason change and a repeated STOPPED.
    _, off, stopped = [line for _, line in list(tx.examples())[:3]]
    yield frame("END", 103, "CANCEL"), None
    yield edit(off, {10: "00000001"}), "- 4 4 103"
    yield off, "A 5 5 0"
    for changes in ({13: "COMPLETE"}, {11: "00000002"}, {12: "OUTPUT_OFF"}):
        yield edit(stopped, changes), "- 5 5 0"
    yield stopped, "E 6 5 0"
    yield stopped, "- 6 5 0"
    yield edit(stopped, {9: "00000007"}), "- 6 5 0"

    # A pause retains the session. END can also supersede a pending SET.
    begin, first = start("B")
    yield begin, None
    yield first, "A 1 1 0"
    yield frame("SET", 101, "00000001,200,+0000,+0000,00000001,000", "B"), None
    pause, still = [line for _, line in list(tx.examples())[3:5]]
    yield pause, "A 2 2 0"
    yield still, "E 3 2 0"
    move = frame("SET", 102, "00000002,167,+0492,+0500,00000002,061", "B")
    yield move, None
    yield tx.vector("B", 102, "A", move[-5:-1].decode(), 4, 2, 1, "ACCEPTED")[1], "A 4 4 0"

    begin, first = start("R")
    yield begin, None
    yield first, "A 1 1 0"
    yield set1, None
    end = frame("END", 102, "CANCEL")
    yield end, None
    yield a2, "- 1 1 102"
    yield tx.vector("R", 102, "A", end[-5:-1].decode(), 3, 1, 0, "OUTPUT_OFF", "CANCEL")[1], "A 3 3 0"

    # No SET after BEGIN. Expiry and the subsequent stop refer to BEGIN.
    yield begin, None
    yield first, "A 1 1 0"
    expired = tx.vector("R", 100, "E", "B3B8", 2, 0, 0, "OUTPUT_OFF", "TARGET_EXPIRED")[1]
    yield expired, "E 2 1 0"
    yield edit(expired, {9: "00000003", 12: "STOPPED"}), "E 3 1 0"
    yield edit(expired, {9: "00000004"}), "- 3 1 0"


def check(tmp, flags):
    history = list(replay())
    assert sum(line.startswith(b"SET,") for line, _ in history) == 674
    direct = sum(result is not None and result.startswith("A ") for _, result in history)
    events = sum(result is not None and result.startswith("E ") for _, result in history)
    assert (direct, events) == (682, 546)
    count = direct + events
    cases = history + list(scenarios())
    wanted = [(line, result) for line, result in cases if result is not None]
    actual = run(tmp, "feedback_match", flags, b"".join(line for line, _ in cases))
    for (line, result), got in zip(wanted, actual.decode("ascii").splitlines(), strict=True):
        assert result == got, (line, result, got)
    ignored = sum(result.startswith("-") for _, result in wanted)
    print("C11", *flags, count, "replay replies,", len(wanted)-count, "scenario replies including",
          ignored, "ignored, ACK references, pending requests and ordering OK")


def prepare(tmp, guide):
    for name in HEADERS:
        header = f"drive_{name}.h"
        if guide:
            doc = (HERE / f"{name}.md").read_text(encoding="utf-8")
            code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_\w+_H\n.*?)^```$", doc, re.M | re.S)
            (tmp / header).write_text(code, encoding="utf-8")
        elif not (SHARED / header).is_file():
            raise FileNotFoundError(SHARED / header)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="compile blocks 5 and 6 from the guides")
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
                        "-fsyntax-only", HERE / "feedback_match_host.c"], check=True)
        for flags in ([], ["-fshort-enums"]):
            check(tmp, flags)
        print("Checked:", "guides 5/6" if args.guide else "saved headers")


if __name__ == "__main__":
    main()
