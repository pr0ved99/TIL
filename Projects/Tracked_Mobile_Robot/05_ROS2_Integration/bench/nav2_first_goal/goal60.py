"""Run one isolated ROOM-02 Gazebo goal along the trajectory from run 89."""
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


def goal(cm=60):
    """Require the station and the original world trace to agree, including heading."""
    with STATIONS.open() as f:
        row, = [r for r in csv.DictReader(f) if r["location"] == "world" and float(r["at_cm"]) == cm]
    world = np.array(json.loads((BASELINE/"world.json").read_text()))
    s = np.r_[0., np.linalg.norm(np.diff(world[:, 1:3], axis=0), axis=1).cumsum()]
    pose = [float(row[k]) for k in ("x_m", "y_m", "yaw_rad")]
    ref = [np.interp(cm/100, s, axis) for axis in (world[:, 1], world[:, 2], np.unwrap(world[:, 3]))]
    if not np.allclose(pose, ref, rtol=0, atol=1e-9):
        raise ValueError("60 cm station differs from the recorded trajectory")
    return [pose[0], pose[1], math.degrees(pose[2])]


def variant(source, digest, changes):
    """Apply reviewed, single-occurrence substitutions without editing the archive."""
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Review archived input before use: {source}")
    code = raw.decode("utf-8")
    for old, new in changes.items():
        if code.count(old) != 1:
            raise ValueError(f"Expected one occurrence of {old!r}")
        code = code.replace(old, new)
    return compile(code, str(source), "exec")


def params30(progress_mm=500, *, force_abort=False):
    """Use the archived 30 mm checker, with an optional simulation progress radius."""
    source = HARNESS.with_name("2026-12-14_sensor_link_27")/"inputs/precise.yaml"
    raw = source.read_bytes()
    old = b"      xy_goal_tolerance: 0.05\n"
    if (hashlib.sha256(raw).hexdigest() !=
            "c8682a2e717a10010b433f1521cc56c0bc6be75fc14d5f2b3eca8b7b0ea8815c" or raw.count(old) != 1):
        raise ValueError("Unexpected controller template")
    raw = raw.replace(old, b"      xy_goal_tolerance: 0.03\n")
    if force_abort:
        # A negative test that fails before the native 2100-count travel guard.
        timeout = b"      movement_time_allowance: 10.0\n"
        if progress_mm != 500 or raw.count(timeout) != 1:
            raise ValueError("Unexpected failure test configuration")
        raw = raw.replace(timeout, b"      movement_time_allowance: 2.0\n")
    if progress_mm == 500:
        return raw
    radius = b"      required_movement_radius: 0.5\n"
    if progress_mm != 200 or raw.count(radius) != 1:
        raise ValueError("Unexpected progress radius")
    return raw.replace(radius, b"      required_movement_radius: 0.2\n")


def write_params30(out, progress_mm=500, *, force_abort=False):
    target = out/"precise_30mm.yaml"
    with target.open("xb") as f:
        f.write(params30(progress_mm, force_abort=force_abort))
    return target


def dv1_twist(values):
    """Project the two integer ROS/DV1 targets back into Gazebo body velocities."""
    from drive_converter import Identity, ros2_set
    from ros2_drive import MM_PER_COUNT

    target = ros2_set(Identity("ros2", 1, 1, 1), 1, 0, 0, values,
                      mm_per_count=MM_PER_COUNT)
    left, right = target.left_cps, target.right_cps
    if max(abs(left), abs(right)) > 500:
        raise ValueError("unexpected DV1 replay limit")
    return ((left+right)*MM_PER_COUNT/2000, 0., 0., 0., 0.,
            (right-left)*MM_PER_COUNT/233)


def runner30(dv1_progress_mm=None, *, with_session=False, force_abort=False):
    # Preserve the 50 ms heartbeat, MPPI model, angular tolerance and graph checks.
    changes = {
        "xy_override_m=.05": "xy_override_m=.03",
        "params=BASE/'precise.yaml'": "params=write_params30(out)",
        "measured==[.05,.12]": "measured==[.03,.12]",
    }
    if force_abort and (not with_session or dv1_progress_mm != 500):
        raise ValueError("failure test requires a DV1 simulation session")
    if dv1_progress_mm is not None:
        if dv1_progress_mm not in (500, 200):
            raise ValueError("Unexpected progress radius")
        # Keep the original gate, its zero latch and the original single publisher.
        changes.update({
            "def send(values_,reason):":
                "def send(values_,reason):\n        values_=dv1_twist(values_)",
            "params=BASE/'precise.yaml'": f"params=write_params30(out,{dv1_progress_mm},force_abort={force_abort})",
            "measured==[.05,.12]": f"measured==[.03,.12,{dv1_progress_mm/1000},{2.0 if force_abort else 10.0}]",
            "measured=[v.double_value":
                "names+=['progress_checker.required_movement_radius',"
                "'progress_checker.movement_time_allowance']\n        measured=[v.double_value",
            "run['tolerances']=measured":
                "run['tolerances']=measured[:2]\n        run['dv1_progress']=measured[2:]",
        })
    if with_session:
        if dv1_progress_mm is None:
            raise ValueError("session requires the DV1 simulation profile")
        changes.update({
            "def send(values_,reason):":
                "def send(values_,reason):\n        values_=session.command(values_,reason)",
            "gate=OutputGate(send)":
                "gate=OutputGate(send)\n    session.attach(node,gate,out)",
            "gate.accepted()":
                "gate.accepted()\n            session.start(bytes(handle.goal_id.uuid).hex())",
            "response=get(result,65)":
                """wait(lambda:result.done() or session.abort_requested,65,'navigation result')
            if session.abort_requested and not result.done():
                event('cancel')
                gate.stop('cancel')
                log('cancel_rpc')
                reply=get(handle.cancel_goal_async())
                run['cancel_ack']=reply.return_code
                run['cancel_matched']=any(bytes(c.goal_id.uuid)==bytes(handle.goal_id.uuid) for c in reply.goals_canceling)
                event('ack')
            response=get(result,65)""",
            "gate.reason==args.mode.replace('arrive','result')":
                "gate.reason==('cancel' if 'cancel' in events else 'result')",
            "gate.stop('result')":
                "session.result(response.status,response.result.error_code)\n            gate.stop('result')",
            "save(out/'timeline.json',timeline)":
                "session.save()\n        save(out/'timeline.json',timeline)",
        })
    return variant(HARNESS/"run.py",
                   "6a0272816fcb9a2daf427259bbd9bb75994a4fdf467fa5f6076496f0f593efff", changes)


def launch(directory, xy_mm=50, dv1_progress_mm=None, *, session=None, cancel=False,
           station_cm=60, force_abort=False):
    if (station_cm not in (15, 60) or (session is not None and dv1_progress_mm is None)
            or ((cancel or force_abort or station_cm != 60) and session is None)):
        raise ValueError("unsupported DV1 simulation session")
    if dv1_progress_mm is not None and (xy_mm != 30 or dv1_progress_mm not in (500, 200)):
        raise ValueError("DV1 simulation requires 30 mm XY and 500 or 200 mm progress")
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

    target = goal(station_cm)
    validate = room02.validate_world

    def select_after_validation():
        # The saved launch geometry includes the old goal. Verify it unmodified first.
        validate()
        if room02.distance([target, target]) <= room02.RADIUS:
            raise ValueError("Blocked simulation goal")
        room02.CENTER = dict(room02.CENTER, goal=target)

    args = [str(HARNESS/"run.py"), "arrive", str(SEED), str(directory)]
    if cancel:
        args[1] = "cancel"
        args.append("--delayed-test")
    # Keep the original isolated-domain, checksum, topic, Gazebo and output gate checks.
    with patch.object(room02, "CENTER", room02.CENTER), \
            patch.object(room02, "validate_world", select_after_validation), \
            patch.object(sys, "argv", args):
        if xy_mm == 50:
            runpy.run_path(args[0], run_name="__main__")
        else:
            exec(runner30(dv1_progress_mm, with_session=session is not None, force_abort=force_abort), {
                "__file__": args[0], "__name__": "__main__", "session": session,
                "dv1_twist": dv1_twist, "write_params30": write_params30,
            })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New output directory (run via local_dds.py)")
    parser.add_argument("--xy-mm", type=int, choices=(30, 50), default=50)
    parser.add_argument("--dv1-progress-mm", type=int, choices=(500, 200),
                        help="Apply DV1 kinematics to the 30 mm simulation with this progress radius")
    args = parser.parse_args()
    launch(args.directory.resolve(), args.xy_mm, args.dv1_progress_mm)
