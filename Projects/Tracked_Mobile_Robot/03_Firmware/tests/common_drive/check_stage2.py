"""Replay both DV1 sources and run the nine PC receive and timing checks offline."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

import check_begin_rx
import check_end_rx
import check_feedback_history
import check_feedback_match
import check_feedback_rx
import check_next_set
import check_set_rx
import check_set_timing
import check_wire_rx
from check_target_order import HERE, LOG, SHARED
from check_wire_common import sender_inputs

BENCH = HERE.parents[2] / "05_ROS2_Integration/bench/nav2_first_goal"
REFERENCE = LOG / "2026-12-30_common_drive"


def replay(tmp):
    # Recreate the pair and selection records without overwriting the references.
    subprocess.run([sys.executable, "-m", "unittest", "test_drive_session"], cwd=BENCH, check=True)
    subprocess.run([sys.executable, "replay_common_drive.py", "--out", tmp], cwd=BENCH, check=True)
    for filename in ("targets.csv", "changes.csv"):
        if (tmp / filename).read_bytes() != (REFERENCE / filename).read_bytes():
            raise ValueError(f"replay differs from {REFERENCE / filename}")
    print("Source replay: targets.csv and changes.csv matched byte for byte", flush=True)


def check_headers(tmp):
    headers = sorted({p.name for folder in (SHARED, tmp) for p in folder.glob("drive_*.h")})
    source = "".join(f"#include <{name}>\n" for name in headers) * 2
    for enabled in (0, 1):
        subprocess.run(["cc", "-std=c11", "-pedantic", "-Wall", "-Wextra", "-Werror",
                        f"-DTMR_TRACK183_ENABLED={enabled}", "-I", tmp, "-I", SHARED,
                        "-x", "c", "-fsyntax-only", "-"], input=source.encode(), check=True)
    print(len(headers), "headers included twice, TRK183 off and on", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="replace only 8 and 9 with their guide code")
    parser.add_argument("--sanitize", action="store_true", help="also check address and undefined behavior")
    args = parser.parse_args()
    if not __debug__:
        parser.error("enable Python assertions")
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        try:
            check_next_set.prepare(tmp, args.guide)
        except FileNotFoundError as exc:
            parser.error(f"missing file {exc}")
        sources = "guides 8/9, saved 1-7" if args.guide else "saved headers only"
        print("Checking:", sources, flush=True)
        check_headers(tmp)
        replay(tmp)
        inputs = sender_inputs()
        builds = [[], ["-fshort-enums"]]
        if args.sanitize:
            builds.append(["-fsanitize=address,undefined", "-fno-sanitize-recover=all", "-no-pie"])
        for flags in builds:
            check_wire_rx.check(tmp, flags, inputs)
            check_set_rx.check(tmp, flags, inputs)
            for module in (check_begin_rx, check_end_rx, check_feedback_rx, check_feedback_match,
                           check_set_timing, check_feedback_history, check_next_set):
                module.check(tmp, flags)
        print("DV1 PC checks passed:", sources)


if __name__ == "__main__":
    main()
