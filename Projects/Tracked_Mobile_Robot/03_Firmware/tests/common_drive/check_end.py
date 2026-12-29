"""Compare the DV1 END guide or saved header to independent PC vectors."""
import argparse
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from check_begin import HERE, SHARED, encode

sys.path.insert(0, str(HERE.parents[2] / "05_ROS2_Integration/bench/nav2_first_goal"))
from drive_wire import frame

HEADER = "drive_end.h"


def examples():
    rows = [frame("END", 103, reason, owner) for owner in ("B", "R")
            for reason in ("RELEASE", "CANCEL", "COMPLETE", "SOURCE_LOST")]
    rows.append(frame("END", 101, "CANCEL"))
    rows.append(encode("END,DV1,B,FFFFFFFF,00000001,0000002A,FFFFFFFE,SOURCE_LOST"))
    if rows[5] != b"END,DV1,R,0000000B,00000016,00000001,00000067,CANCEL,10E7\n":
        raise ValueError("END reference changed")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="compile the C block from end.md")
    args = parser.parse_args()
    expected = examples()
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        if args.guide:
            doc = (HERE / "end.md").read_text(encoding="utf-8")
            blocks = re.findall(r"^```c\n(#ifndef TMR_DRIVE_END_H\n.*?)^```$", doc, re.M | re.S)
            if len(blocks) != 1 or expected[5].decode("ascii") not in doc:
                parser.error("missing or inconsistent END guide")
            (tmp / HEADER).write_text(blocks[0], encoding="utf-8")
        elif not (SHARED / HEADER).is_file():
            parser.error(f"missing saved header {SHARED / HEADER}")
        for options in ([], ["-fshort-enums"]):
            exe = tmp / "end_host"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            "-O2", *options, "-DTMR_TRACK183_ENABLED=1", "-I", tmp, "-I", SHARED,
                            HERE / "end_host.c", "-o", exe], check=True)
            lines = subprocess.check_output([exe]).splitlines(keepends=True)
            if lines != expected:
                raise ValueError(f"unexpected END bytes: {lines!r}")
            print("C11", *options, len(lines), "END frames, invalid fields and buffer boundaries passed")
        print("Checked:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
