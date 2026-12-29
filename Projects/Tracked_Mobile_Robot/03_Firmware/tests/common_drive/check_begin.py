"""Compare DV1 BEGIN produced by C with independently encoded host vectors."""
import argparse
import binascii
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SHARED = HERE.parents[1] / "shared"
HEADER = "drive_begin.h"
BODIES = (
    "BEGIN,DV1,R,0000000B,00000016,00000001,00000064,00000001,G,I,"
    "150,180,100,200,150,150,180,100,200,150,250,00,AUT,AUT",
    "BEGIN,DV1,B,FFFFFFFF,00000001,0000002A,FFFFF000,FFFFFFFF,A,I,"
    "001,001,000,000,AUT,900,900,300,500,000,100,60,000,900",
    "BEGIN,DV1,B,FFFFFFFF,00000001,0000002A,FFFFF000,FFFFFFFF,A,I,"
    "200,150,099,004,150,120,135,070,250,AUT,500,02,900,000",
)


def encode(body):
    data = body.encode("ascii")
    return data + f",{binascii.crc_hqx(data, 0xffff):04X}\n".encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="compile only the block from begin.md")
    args = parser.parse_args()
    examples = [encode(body) for body in BODIES]
    if not examples[0].endswith(b",B3B8\n") or any(len(row) != 121 for row in examples):
        parser.error("invalid test vectors")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        if args.guide:
            doc = (HERE / "begin.md").read_text(encoding="utf-8")
            blocks = re.findall(r"^```c\n(#ifndef TMR_DRIVE_BEGIN_H\n.*?)^```$", doc, re.M | re.S)
            if len(blocks) != 1 or examples[0].decode("ascii") not in doc:
                parser.error("missing or inconsistent BEGIN guide")
            (tmp / HEADER).write_text(blocks[0], encoding="utf-8")
        elif not (SHARED / HEADER).is_file():
            parser.error(f"missing saved header {SHARED / HEADER}")
        for options in ([], ["-fshort-enums"]):
            exe = tmp / "begin"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            "-O2", *options, "-DTMR_TRACK183_ENABLED=1",
                            "-I", str(tmp), "-I", str(SHARED), str(HERE / "begin_host.c"),
                            "-o", str(exe)], check=True)
            lines = subprocess.check_output([exe]).splitlines(keepends=True)
            if lines != examples:
                raise ValueError(f"unexpected BEGIN bytes: {lines!r}")
            print("C11", *options, "3 vectors with CRC, buffer boundaries and invalid inputs passed")
        print("Checked:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
