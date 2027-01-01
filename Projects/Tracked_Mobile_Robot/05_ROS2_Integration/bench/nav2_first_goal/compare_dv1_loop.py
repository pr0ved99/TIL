"""Compare the ROOM-02 60 cm arrivals with and without the DV1 speed projection."""
import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np

from analyze_goal60 import analyze, check, original
from compare_goal60 import verify_inputs
from goal60 import BASELINE, LOG, goal
from ros2_drive import MM_PER_COUNT

PREVIOUS = LOG / "2026-12-31_drive_goal30"
HERE = LOG / "2027-01-02_nav2_dv1_loop"


def axis_peak(commands):
    """Independently invert the received Gazebo twist into signed track CPS."""
    v, w = commands[:, 1]*1000, commands[:, 6]
    axes = np.column_stack([v-116.5*w, v+116.5*w]) / MM_PER_COUNT
    rounded = np.rint(axes)
    check(np.isfinite(axes).all() and np.max(abs(rounded)) <= 500
          and np.allclose(axes, rounded, rtol=0, atol=1e-8), "invalid track targets")
    return np.max(abs(rounded), axis=0).astype(int).tolist()


def trial(folder, radius, baseline, progress=None, *, aborted=False):
    record = analyze(folder, goal(), radius, baseline, 30, details=True,
                     dv1_progress_mm=progress, progress_abort=aborted)
    commands = np.array(original.read(folder/"command.json"))
    if progress is not None:
        record["axis_peak_cps"] = axis_peak(commands)
    motion = np.flatnonzero(commands[:, 1] > 0)
    zero = record["approach"]["zero_s"]
    # 80 mm/s exceeds the new top speed. Use a common threshold near the end.
    record["approach"].pop("below80_ms")
    high = np.flatnonzero(commands[:, 1] >= .040)
    check(len(high), "motion never reached 40 mm/s")
    record["approach"]["below40_ms"] = round(float(zero-commands[high[-1]+1, 0])*1000, 3)
    record["approach"]["one_second_before_mm_s"] = round(float(
        commands[np.searchsorted(commands[:, 0], zero-1., side="right")-1, 1])*1000, 3)
    record["progress_mm"] = 500 if progress is None else progress
    record["code"] = original.read(folder/"run.json")["code"]
    record["moving_count"] = len(motion)
    return record


def group(rows):
    return dict(trials=rows, stats=dict(
        success=sum(r["status"] == 4 for r in rows),
        within_30mm=sum(r["world"]["within"] for r in rows),
        within_50mm=sum(r["common_50mm"] for r in rows),
        duration_s=median(r["duration_s"] for r in rows),
        remaining_mm=median(r["world"]["mm"] for r in rows),
        last_mm_s=median(r["approach"]["last_mm_s"] for r in rows),
        below40_ms=median(r["approach"]["below40_ms"] for r in rows),
        one_second_before_mm_s=median(r["approach"]["one_second_before_mm_s"] for r in rows),
        max_after_zero_mm=max(r["approach"]["max_after_zero_mm"] for r in rows),
    ))


def comparison(root):
    if not __debug__:
        raise RuntimeError("Archived checks require assertions")
    verify_inputs(PREVIOUS)
    verify_inputs(root, extra=("progress500",))
    radius = original.setup()
    baseline = original.read(BASELINE/"run.json")
    reference = [trial(PREVIOUS/f"run{i}", radius, baseline) for i in (1, 2, 3)]
    blocked = trial(root/"progress500", radius, baseline, 500, aborted=True)
    limited = [trial(root/f"run{i}", radius, baseline, 200) for i in (1, 2, 3)]
    return dict(reference=group(reference), progress500=blocked, dv1=group(limited))


def curve(folder, record):
    world = np.array(original.read(folder/"world.json"))
    cmd = np.array(original.read(folder/"command.json"))
    start = original.read(folder/"run.json")["events"]["send"]
    zero = record["approach"]["zero_s"]
    distance = np.linalg.norm(world[:, 1:3]-goal()[:2], axis=1)*1000
    points = np.flatnonzero((world[:, 0] >= start) & (world[:, 0] <= zero+.4))
    return dict(
        remaining=[[round(float(world[i, 0]-start), 3), round(float(distance[i]), 2)]
                   for i in points[::4]],
        speed=[[round(float(t-zero), 3), round(float(v)*1000, 3)]
               for t, v, *_ in cmd if -1.6 <= t-zero < .2],
    )


def render(root, results):
    data = {}
    for key, directory in (("reference", PREVIOUS), ("dv1", root)):
        data[key] = [curve(directory/f"run{i}", row)
                     for i, row in enumerate(results[key]["trials"], start=1)]
    data["progress500"] = curve(root/"progress500", results["progress500"])
    template = Path(__file__).with_suffix(".html.in").read_text()
    return template.replace("__DATA__", json.dumps(dict(curves=data, results=results),
                                                   allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    results = comparison(args.root)
    if args.html:
        args.html.write_text(render(args.root, results))
    print(json.dumps(results, indent=2, allow_nan=False))
