"""Replay both ROOM-02 XY tolerances on the same 60 cm goal, without starting ROS."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

from analyze_goal60 import analyze, check, original
from goal60 import BASELINE, LOG, goal

PREVIOUS = LOG/"2026-12-31_drive_goal60"


def verify_inputs(root, *, extra=()):
    """Check each source before decoding, including controller settings where present."""
    groups = ("run1", "run2", "run3", *extra)
    actual = sorted(p for name in groups for p in (root/name).iterdir())
    expected = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}\n"
                       for p in actual)
    check(expected == (root/"evidence.sha256").read_text(), f"evidence differs in {root}")


def stats(rows):
    return {
        "nav2_success": sum(r["status"] == 4 for r in rows),
        "within_50mm": sum(r["common_50mm"] for r in rows),
        "within_setting": sum(r["world"]["within"] for r in rows),
        "median_mm": median(r["world"]["mm"] for r in rows),
        "max_mm": max(r["world"]["mm"] for r in rows),
        "median_duration_s": median(r["duration_s"] for r in rows),
        "median_last_mm_s": median(r["approach"]["last_mm_s"] for r in rows),
        "median_below80_ms": median(r["approach"]["below80_ms"] for r in rows),
        "max_displacement_mm": max(r["approach"]["max_after_zero_mm"] for r in rows),
    }


def comparison(root):
    if not __debug__:
        raise RuntimeError("Archived checks require assertions")
    radius = original.setup()
    baseline = original.read(BASELINE/"run.json")
    target = goal()
    results = {}
    for xy, directory in ((50, PREVIOUS), (30, root)):
        verify_inputs(directory)
        rows = [analyze(directory/f"run{i}", target, radius, baseline, xy, details=True)
                for i in range(1, 4)]
        results[str(xy)] = dict(stats=stats(rows), trials=rows)
    return results


def render(root, results):
    """Final forward commands aligned on the first continuous zero, in simulation time."""
    curves = {}
    for key, directory in (("50", PREVIOUS), ("30", root)):
        curves[key] = []
        for i, trial in enumerate(results[key]["trials"], start=1):
            zero = trial["approach"]["zero_s"]
            commands = original.read(directory/f"run{i}/command.json")
            curves[key].append([[round(t-zero, 4), round(v*1000, 3)]
                                for t, v, *_ in commands if -1.55 <= t-zero <= .17])
    data = json.dumps(dict(groups=results, curves=curves), allow_nan=False, separators=(",", ":"))
    template = Path(__file__).with_name("goal_tolerance.html.in").read_text()
    return template.replace("__DATA__", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="30 mm directory with run1..3 and evidence.sha256")
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    results = comparison(args.root)
    if args.html:
        args.html.write_text(render(args.root, results))
    print(json.dumps(results, indent=2, allow_nan=False))
