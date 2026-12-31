"""Repeat one archived ROOM-02 Gazebo arrival with a goal 60 cm along run 89."""
import csv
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


def launch(directory):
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
        runpy.run_path(args[0], run_name="__main__")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: local_dds.py python3 -B goal60.py NEW_DIRECTORY")
    launch(Path(sys.argv[1]).resolve())
