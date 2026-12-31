"""Repeat one archived ROOM-02 Gazebo arrival with a goal 60 cm along run 89."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
LOG = HERE.parents[2]/"assets/logs/sensor_design"
HARNESS = LOG/"2026-12-14_sensor_link_30"
BASELINE = LOG/"2026-12-17_sensor_link_89/arrive/ros"
STATIONS = LOG/"2026-12-31_drive_route/stations.csv"
SEED = 2703


def goal():
    """Require the station and the original world trace to agree, including heading."""
    with STATIONS.open() as f:
        row, = [r for r in csv.DictReader(f) if r["location"] == "world" and float(r["at_cm"]) == 60]
    world = np.array(json.loads((BASELINE/"world.json").read_text()))
    s = np.r_[0., np.linalg.norm(np.diff(world[:, 1:3], axis=0), axis=1).cumsum()]
    pose = [float(row[k]) for k in ("x_m", "y_m", "yaw_rad")]
    ref = [np.interp(.6, s, axis) for axis in (world[:, 1], world[:, 2], np.unwrap(world[:, 3]))]
    if not np.allclose(pose, ref, rtol=0, atol=1e-9):
        raise ValueError("60 cm station differs from the recorded trajectory")
    return [pose[0], pose[1], math.degrees(pose[2])]


def variant(source, digest, changes):
    """Adapt only pinned numeric settings in an immutable archived script."""
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Review archived input before use: {source}")
    code = raw.decode("utf-8")
    for old, new in changes.items():
        if code.count(old) != 1:
            raise ValueError(f"Expected one occurrence of {old!r}")
        code = code.replace(old, new)
    return compile(code, str(source), "exec")


def params30():
    """Reproduce the exact controller file with a single setting changed."""
    source = HARNESS.with_name("2026-12-14_sensor_link_27")/"inputs/precise.yaml"
    raw = source.read_bytes()
    old = b"      xy_goal_tolerance: 0.05\n"
    if (hashlib.sha256(raw).hexdigest() !=
            "c8682a2e717a10010b433f1521cc56c0bc6be75fc14d5f2b3eca8b7b0ea8815c" or raw.count(old) != 1):
        raise ValueError("Unexpected controller template")
    return raw.replace(old, b"      xy_goal_tolerance: 0.03\n")


def write_params30(out):
    target = out/"precise_30mm.yaml"
    with target.open("xb") as f:
        f.write(params30())
    return target


def runner30():
    # Preserve the 50 ms heartbeat, MPPI model, angular tolerance and graph checks.
    return variant(HARNESS/"run.py",
                   "6a0272816fcb9a2daf427259bbd9bb75994a4fdf467fa5f6076496f0f593efff", {
                       "xy_override_m=.05": "xy_override_m=.03",
                       "params=BASE/'precise.yaml'": "params=write_params30(out)",
                       "measured==[.05,.12]": "measured==[.03,.12]",
                   })


def launch(directory, xy_mm=50):
    if xy_mm not in (30, 50):
        raise ValueError("Choose 30 or 50 mm")
    if not __debug__ or directory.exists():
        raise ValueError("Enable checks and choose a new simulation output directory")
    sys.path.insert(0, str(HERE.parent/"encoder_odom"))
    from local_dds import UDP, check_local
    check_local(os.environ)
    if not all(os.environ.get(k) == v for k, v in UDP.items()):
        raise RuntimeError("Run via local_dds.py")
    sys.path.insert(0, str(HARNESS.with_name("2026-12-14_sensor_link_29")))
    sys.path.insert(0, str(HARNESS))
    import room02

    target = goal()
    validate = room02.validate_world

    def select_after_validation():
        # The saved launch geometry includes the old goal. Verify it unmodified first.
        validate()
        if room02.distance([target, target]) <= room02.RADIUS:
            raise ValueError("Blocked simulation goal")
        room02.CENTER = dict(room02.CENTER, goal=target)

    args = [str(HARNESS/"run.py"), "arrive", str(SEED), str(directory)]
    # Keep the original isolated-domain, checksum, topic, Gazebo and output gate checks.
    with patch.object(room02, "CENTER", room02.CENTER), \
            patch.object(room02, "validate_world", select_after_validation), \
            patch.object(sys, "argv", args):
        if xy_mm == 50:
            runpy.run_path(args[0], run_name="__main__")
        else:
            exec(runner30(), {"__file__": args[0], "__name__": "__main__",
                              "write_params30": write_params30})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New output directory (run via local_dds.py)")
    parser.add_argument("--xy-mm", type=int, choices=(30, 50), default=50)
    args = parser.parse_args()
    launch(args.directory.resolve(), args.xy_mm)
