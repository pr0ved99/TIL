"""Run the target order checks against a saved header or explicitly against the guide."""
import argparse
import csv
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SHARED = HERE.parents[1] / "shared"
LOG = HERE.parents[2] / "assets/logs/sensor_design"
HEADER = "drive_session.h"


def rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def replay(exe):
    references = rows(LOG / "2026-12-18_sensor_link_103/targets.csv")
    for route, expected in (("arrive", 172), ("cancel", 84), ("cancel100", 81)):
        folder = LOG / "2026-12-17_sensor_link_89" / route
        inputs = rows(folder / "targets.csv")
        commands = [r for r in rows(folder / "native.csv")
                    if r["event"] == "CMD" and (int(r["vx_mmps"]) or int(r["w_mradps"]))]
        goals = [r for r in references if r["case"] == route]
        assert len(inputs) == len(commands) == len(goals) == expected
        data = []
        for i, (source, command, goal) in enumerate(zip(inputs, commands, goals, strict=True)):
            assert source["ms"] == goal["ms"] and source["sample"] == goal["sample"]
            assert int(command["ms"]) == 250 + int(source["ms"])  # Simulated ARM and zero.
            assert all(source[k] == command[k] for k in ("vx_mmps", "w_mradps"))
            assert int(command["seq"]) == int(commands[0]["seq"]) + i
            data.append(f'{source["sample"]} {goal["goal_L"]} {goal["goal_R"]}\n')
        sent = "".join(data)
        out = subprocess.run([exe], input=sent, text=True, capture_output=True, check=True)
        assert out.stdout == sent
        gaps = sum(int(b["sample"]) - int(a["sample"]) - 1 for a, b in zip(inputs, inputs[1:]))
        print(f"{route}: {expected} target pairs, {gaps} skipped inputs, continuous mock UART")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="extract C from target_order.md")
    args = parser.parse_args()
    if not __debug__:
        parser.error("run with Python assertions enabled")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        if args.guide:
            doc = (HERE / "target_order.md").read_text(encoding="utf-8")
            block = re.search(r"```c\n(#ifndef TMR_DRIVE_SESSION_H\n.*?)```", doc, re.S)
            if not block:
                parser.error("missing drive_session.h code block")
            (tmp / HEADER).write_text(block[1], encoding="utf-8")
        elif not (SHARED / HEADER).is_file():
            parser.error(f"missing saved file {SHARED / HEADER}")
        exe = tmp / "order"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-DTMR_TRACK183_ENABLED=1", "-I", str(tmp), "-I", str(SHARED),
                        str(HERE / "target_order_host.c"), "-o", str(exe)], check=True)
        replay(exe)
        print("Passed:", "guide only" if args.guide else SHARED / HEADER)


if __name__ == "__main__":
    main()
