"""Compare DV1 bytes before and after the shared helpers, only in a temporary directory."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from check_begin import HERE, SHARED
import check_feedback_wire
import check_set

COMMON = "drive_wire_common.h"
MESSAGES = {"begin": 3, "set": 681, "end": 10, "feedback_wire": 1237}


def original_headers():
    # Use the standalone guides so the comparison also works after editing the saved headers.
    headers = {}
    for name in MESSAGES:
        doc = (HERE / f"{name}.md").read_text(encoding="utf-8")
        code, = re.findall(r"^```c\n(#ifndef TMR_DRIVE_\w+_H\n.*?)^```$", doc, re.M | re.S)
        headers[f"drive_{name}.h"] = code
    return headers


def proposed_headers(original):
    doc = (HERE / "wire_common.md").read_text(encoding="utf-8")
    headers = original.copy()
    for section in doc.split("### ")[1:]:
        block, = re.findall(r"^```c\n(.*?)^```$", section, re.M | re.S)
        if block.startswith("#ifndef TMR_DRIVE_WIRE_COMMON_H"):
            headers[COMMON] = block
            continue
        name, first, last = re.search(r"shared/(drive_\w+\.h)#L(\d+)-L(\d+)", section).groups()
        lines = headers[name].splitlines(keepends=True)
        span = slice(int(first) - 1, int(last))
        if lines[span] != original[name].splitlines(keepends=True)[span]:
            raise ValueError(f"overlapping or shifted guide edit in {name}")
        lines[span] = [block]
        headers[name] = "".join(lines)
    if COMMON not in headers or any(headers[n] == original[n] for n in original):
        raise ValueError("incomplete wire_common.md")
    return headers


def run(directory, name, flags, data=b""):
    exe = directory / name
    subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2",
                    *flags, "-DTMR_TRACK183_ENABLED=1", "-I", directory, "-I", SHARED,
                    HERE / f"{name}_host.c", "-o", exe], check=True)
    return subprocess.check_output([exe], input=data)


def sender_inputs():
    feedback = [*check_feedback_wire.examples(), *check_feedback_wire.replay()]
    return {
        "set": "".join(" ".join(map(str, row)) + "\n" for row in check_set.vectors()).encode(),
        "feedback_wire": "".join(row for row, _ in feedback).encode(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="apply the proposed edits in memory")
    args = parser.parse_args()
    original = original_headers()
    if args.guide:
        current = proposed_headers(original)
    else:
        if not (SHARED / COMMON).is_file():
            parser.error(f"missing saved header {SHARED / COMMON}")
        current = {n: (SHARED / n).read_text(encoding="utf-8") for n in (*original, COMMON)}
    inputs = sender_inputs()
    with tempfile.TemporaryDirectory() as folder:
        before, after = Path(folder) / "before", Path(folder) / "after"
        for directory, sources in ((before, original), (after, current)):
            directory.mkdir()
            for name, code in sources.items():
                (directory / name).write_text(code, encoding="utf-8")
        for flags in ([], ["-fshort-enums"]):
            run(after, "wire_common", flags)
            size = 0
            for name, count in MESSAGES.items():
                data = inputs.get(name, b"")
                first = run(before, name, flags, data)
                second = run(after, name, flags, data)
                if first != second or first.count(b"\n") != count:
                    raise ValueError(f"{name} changed or incomplete")
                size += len(second)
            print("C11", *flags, sum(MESSAGES.values()), "frames,", size, "bytes matched")
        print("Checked:", "guide only" if args.guide else SHARED)


if __name__ == "__main__":
    main()
