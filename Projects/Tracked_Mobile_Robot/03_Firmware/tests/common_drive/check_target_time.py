"""Compare the common C target timer with the single-clock PC reference."""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from check_target_order import HERE, LOG, SHARED, rows

sys.path.insert(0, str(HERE.parents[2] / "05_ROS2_Integration/bench/nav2_first_goal"))
from drive_session import SpeedInput

HEADER = "drive_target_time.h"


def replay(exe, case, records, delay_ms=0):
    # Keep the historical 150 ms tests independent from this new 200 ms contract.
    model = SpeedInput(expiry_ms=200, max_cps=500)
    token = model.grant(0, "ros")
    commands, expected = [], []
    for row in records:
        sent, stamp, seq, l_cps, r_cps = (
            int(row[k]) for k in ("ms", "stamp", "sample", "goal_L", "goal_R"))
        transit = delay_ms if seq == 115 else 0
        now = sent + transit
        commands.append(f"{sent} {stamp} {transit} {seq} {l_cps} {r_cps}\n")
        if not model.set_cps(now, token, seq, stamp, l_cps, r_cps):
            assert model.closed == "expired" and model.target == (0, 0)
            expected.append("expired")
            break
        left, right = model.target
        expected.append(f"{model.seq} {left} {right} {model.deadline - now}")
    result = subprocess.run([exe], input="".join(commands), text=True,
                            stdout=subprocess.PIPE, check=True)
    assert result.stdout.splitlines() == expected, (case, delay_ms)
    return expected


def check_cases(exe):
    reference = rows(LOG / "2026-12-18_sensor_link_103/targets.csv")
    for case, count in (("arrive", 172), ("cancel", 84), ("cancel100", 81)):
        records = [row for row in reference if row["case"] == case]
        source = rows(LOG / "2026-12-17_sensor_link_89" / case / "targets.csv")
        assert len(records) == len(source) == count
        for goal, raw in zip(records, source, strict=True):
            assert goal["sample"] == raw["sample"] and goal["ms"] == raw["ms"]
            assert int(goal["stamp"]) == int(raw["ms"]) - int(raw["age_ms"])
        answers = replay(exe, case, records)
        assert len(answers) == count and "expired" not in answers
        print(f"{case}: {count} pairs and remaining times match")
        if case == "cancel100":
            cut = next(i for i, r in enumerate(records) if r["sample"] == "115")
            assert records[cut - 1]["sample"] == "113"
            before = records[:cut + 1]
            assert replay(exe, case, before, 67)[-1] == "115 500 495 101"
            assert replay(exe, case, before, 68)[-1] == "expired"
            print("sample 115: +67 ms accepted, +68 ms previous session expired")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="test the Markdown block only")
    args = parser.parse_args()
    if not __debug__:
        parser.error("run with Python assertions enabled")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        if args.guide:
            md = (HERE / "target_time.md").read_text(encoding="utf-8")
            blocks = re.findall(r"```c\n(#ifndef TMR_DRIVE_TARGET_TIME_H\n.*?)```", md, re.S)
            if len(blocks) != 1:
                parser.error("expected one drive_target_time.h block")
            (tmp / HEADER).write_text(blocks[0], encoding="utf-8")
        elif not (SHARED / HEADER).is_file():
            parser.error(f"missing saved file {SHARED / HEADER}")
        exe = tmp / "time_check"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-DTMR_TRACK183_ENABLED=1", "-I", str(tmp), "-I", str(SHARED),
                        str(HERE / "target_time_host.c"), "-o", str(exe)], check=True)
        check_cases(exe)
        print("Passed:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
