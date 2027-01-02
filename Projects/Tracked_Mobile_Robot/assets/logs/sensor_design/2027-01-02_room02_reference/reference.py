"""ROOM-02 static cross-check. Reads files only. Distances are in mm."""
import gzip
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
RV = HERE.parent/"2027-01-02_room02_rviz"
sys.path.insert(0, str(HERE.parents[3]/"05_ROS2_Integration/bench/room_localization"))
from room_data import Room, require, rot, sensor_bag

SPACING = 233.0


def stable(path):
    with gzip.open(path) as f:
        rows = [json.loads(line) for line in f][-100:]
    require(len(rows) == 100, "insufficient status")
    statuses = [r["status"] for r in rows]
    for r, s in zip(rows, statuses):
        p, v = s["pair41"], s["k1"]
        require(p["mode"] == "TRK183" and p["state"] == "MATCH" and not s["stm_stale"]
                and s["encoder_valid"] and s["reason"] == "ESTOP_ACTIVE"
                and v["valid"] and v["state"] == "BOTH_LOW"
                and not any([s["left_pwm"], s["right_pwm"], s["left_cps"], s["right_cps"],
                             r["capture_timing"]["control_frames"]]), "unexpected status")
    identities = {(s["boot_id"], s["pair41"]["stm"], s["left_count"], s["right_count"]) for s in statuses}
    require(len(identities) == 1 and len({s["tel_count"] for s in statuses}) >= 2, "count or boot change")
    return dict(identity=list(identities.pop()), reports=len(rows), end=rows[-1]["pc_time"],
                distinct_tel=len({s["tel_count"] for s in statuses}))


def ray_cells(room, pose, source, direction):
    # Follow a ray through exact grid crossings. Stop at the first unknown cell, too.
    p = (pose[:2]+rot(pose[2])@source-room.origin)/room.step
    v = rot(pose[2])@np.asarray(direction)
    x, y = np.floor(p).astype(int)
    entry = 0.
    first = None
    for _ in range(sum(room.grid.shape)):
        require(0 <= y < room.grid.shape[0] and 0 <= x < room.grid.shape[1], "ray leaves map")
        edge = np.array([x+(v[0]>0), y+(v[1]>0)])
        t = np.divide(edge-p, v, out=np.full(2, np.inf), where=v!=0.)
        far = np.min(t)
        value = room.grid[y, x]
        if first is not None and value != 0:
            first["contiguous_end_mm"] = round(entry*room.step*1000, 1)
            return first
        require(value in (254, 0), "unknown surface")
        if first is None and value == 0:
            first = dict(cell=[int(x), int(y)],
                         along_ray_mm=[round(a*room.step*1000, 1) for a in (entry, far)])
        x += int(np.sign(v[0])) if t[0] == far else 0
        y += int(np.sign(v[1])) if t[1] == far else 0
        entry = far
    raise ValueError("missing surface")


def distance(clouds, source, direction):
    # Equal weight per scan. The ±20 mm band is transverse, not a range tolerance.
    u = np.array(direction)
    v = np.array([-u[1], u[0]])
    samples = []
    for cloud in clouds:
        p = (cloud-source)*1000
        ranges = p[(abs(p@v) <= 20) & (p@u > 0)]@u
        if ranges.size:
            samples.append(np.median(ranges))
    require(len(samples) >= len(clouds)/2, "few usable scans")
    return dict(scans=len(samples), p10_p50_p90_mm=np.round(np.percentile(samples, [10, 50, 90]), 1).tolist())


def references():
    old, current = stable(RV/"final_low.ndjson.gz"), stable(HERE/"usb_only.ndjson.gz")
    require(old["identity"] == current["identity"], "boot or counts changed")
    data = json.loads((RV/"preview.json").read_text())
    measurement = json.loads((RV/"measurement.json").read_text())
    room = Room()
    require(room.digest == data["map_sha256"], "map changed")
    x, y, angle = data["pose_xy_yaw_deg"]
    pose = np.array([x, y, math.radians(angle)])
    _, _, scans, _, laser = sensor_bag(RV/"bag")
    n = measurement["forwarded"]
    require(n == 68 and len(scans) == 145 and np.allclose(laser, measurement["mount"][:2]), "sensor geometry")
    result = dict(previous=old, current=current, laser_offset_mm=(laser*1000).round(3).tolist(),
                  heading_deg=round(angle, 3), input_scans=n)
    for key, direction in [("A", [-1, 0]), ("B", [0, 1])]:
        result[key] = dict(scan=distance(scans[:n], laser, direction),
                           map=ray_cells(room, pose, laser, direction))
    return result


def compare(ref, *, rear_mm=None, left_mm=None, left_tip_mm=None, right_tip_mm=None):
    """Distances parallel to body axes. Heading is relative to a shared rear plane."""
    readings = dict(A=rear_mm, B=left_mm, C=left_tip_mm, D=right_tip_mm)
    out = {}
    for key, value in readings.items():
        if value is None:
            continue
        require(type(value) in (int, float) and math.isfinite(value) and value > 0, "invalid mm")
        out[key] = dict(measured_mm=value)
        if key in ("A", "B"):
            out[key]["minus_scan_mm"] = round(value-ref[key]["scan"]["p10_p50_p90_mm"][1], 1)
    if left_tip_mm is not None and right_tip_mm is not None:
        angle = math.atan2(right_tip_mm-left_tip_mm, SPACING)
        out["relative_to_rear_normal_deg"] = round(math.degrees(angle), 2)
        if rear_mm is not None:
            reach = rear_mm - (left_tip_mm + right_tip_mm)/2 - ref["laser_offset_mm"][0]
            out["implied_rear_overhang_mm"] = round(reach, 1)
    return out


if __name__ == "__main__":
    print(json.dumps(references(), ensure_ascii=False, indent=2))
