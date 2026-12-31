"""Check two archived pivot references. No ROS graph, camera, or serial input."""
import argparse
import cmath
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path
from statistics import median
from xml.etree import ElementTree

import cv2 as cv
import numpy as np
import xacro

from wheel_odom import PROJECT, URDF

HERE = Path(__file__).resolve().parent
LOGS = PROJECT / "assets/logs/sensor_design"
VIDEO = LOGS / "2026-12-29_sensor_link_183/pivot_video"
EKF = LOGS / "2026-12-31_drive_ekf"
SAVED = LOGS / "2026-12-31_drive_reference/edges.csv"
# Same half-resolution calibration as the original analysis.
PITCH_PX = 542
BANDS = (175, 225, 265)
THRESHOLDS = (35, 39, 43)
NOMINAL = (225, 39)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def track_scale():
    robot = ElementTree.fromstring(xacro.process_file(
        str(URDF), mappings={"physical_c1": "true"}).toxml())
    joint = robot.find("joint[@name='base_footprint_joint']")
    origin = joint.find("origin")
    require(joint.get("type") == "fixed"
            and joint.find("parent").get("link") == "base_footprint"
            and joint.find("child").get("link") == "base_link"
            and all(float(a) == 0 for a in origin.get("rpy", "0 0 0").split())
            and list(map(float, origin.get("xyz").split()))[:2] == [0, 0],
            "base_link has a planar offset or rotation")
    boxes = []
    for visual in robot.findall("link[@name='base_link']/visual"):
        if visual.find("material").get("name") == "track_gray":
            xyz = visual.find("origin").get("xyz")
            boxes.append(tuple(map(float, xyz.split()))[:2])
    require(len(boxes) == 2 and all(x == 0 for x, _ in boxes)
            and boxes[0][1] == -boxes[1][1] and boxes[0][1] != 0,
            "track boxes not centred on base_footprint")
    return 2000 * abs(boxes[0][1]) / PITCH_PX


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def clips():
    spec = importlib.util.spec_from_file_location("pivot_video", VIDEO / "video.py")
    source = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    frames = read(VIDEO / "video.csv")
    for name, (center, pre, _, post) in source.CLIPS.items():
        quiet = [r for r in frames if r["clip"] == Path(name).stem and r["window"] != "sweep"]
        require([(r["window"], int(r["frame"])) for r in quiet] ==
                [("pre", i) for i in pre] + [("post", i) for i in post]
                and len(pre) == len(post) == 4, "missing or duplicate stationary frames")
        yield name, center, quiet


def upright(gray, center, frame):
    # Undo camera shift and both rotations about the original reference.
    # Deliberately do not use the fitted body translation or body scale here.
    angle = float(frame["bg_deg"]) + float(frame["yaw_deg"])
    m = cv.getRotationMatrix2D(center, angle, 1)
    m[:, 2] += (float(frame["bg_right_px"]), float(frame["bg_down_px"]))
    return cv.warpAffine(gray, m, gray.shape[::-1], flags=cv.INTER_LINEAR | cv.WARP_INVERSE_MAP)


def edges(gray, center, band, threshold):
    """Outer tread edges in the two clips. Search windows in half-size pixels."""
    x, y = center
    profile = np.median(gray[y-band:y+band], axis=0)
    sides = []
    for sign in (-1, 1):
        xs = x + sign * np.arange(260, 370)
        smooth = np.convolve(profile[xs], [.25, .5, .25], "valid")
        drop = smooth[:-3] - smooth[3:]
        i = int(np.argmax(drop))
        require(0 < i < len(drop)-1 and drop[i] > 6, "indistinct outer edge")
        sides.append(xs[i+1] + sign * 1.5)
    require(610 < sides[1]-sides[0] < 650, "unexpected envelope width")
    mid = round(sum(sides)/2)
    ends = []
    for sign in (-1, 1):
        # Sample the outer half of each track to avoid the white connector.
        xs = mid + sign * (PITCH_PX//2 + np.arange(5, 26))
        for dy in (-1, 1):
            ys = y + dy * np.arange(275, 348)
            bright = np.flatnonzero(np.median(gray[np.ix_(ys, xs)], axis=1) > threshold)
            require(len(bright) and 0 < bright[-1] < len(ys)-1, "indistinct track tip")
            ends.append(int(ys[bright[-1]]))
        require(585 < ends[-1]-ends[-2] < 635, "unexpected track length")
    return dict(zip(("left", "right", "left_top", "left_bottom",
                     "right_top", "right_bottom"), [*sides, *ends]))


def measure():
    hashes = {s: h for h, s in (r.split() for r in (VIDEO/"raw.sha256").read_text().splitlines())}
    for name, center, quiet in clips():
        path = VIDEO / "raw" / name
        with path.open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == hashes["raw/"+name],
                    "clip hash mismatch")
        keep = {int(r["frame"]): r for r in quiet}
        video = cv.VideoCapture(str(path))
        try:
            require(video.get(cv.CAP_PROP_FPS) == 30, "unexpected frame rate")
            for i in range(max(keep)+1):
                require(video.grab(), f"missing frame {i}")
                if i and i not in keep:
                    continue
                ok, image = video.retrieve()
                require(ok and image.shape[:2] == (3840, 2160), "unexpected orientation")
                gray = cv.resize(cv.cvtColor(image, cv.COLOR_BGR2GRAY), (1080, 1920),
                                 interpolation=cv.INTER_AREA)
                if i:
                    gray = upright(gray, center, keep[i])
                for band in BANDS:
                    for threshold in THRESHOLDS:
                        yield dict(clip=path.stem, frame=i, band=band, threshold=threshold,
                                   **edges(gray, center, band, threshold))
        finally:
            video.release()


def rot(degrees):
    # Positive image Y is down. Negative ROS yaw gives clockwise screen motion.
    return cmath.rect(1, -math.radians(degrees))


def midpoint(row, tracks=("left", "right")):
    x = (float(row["left"]) + float(row["right"]))/2
    y = sum(float(row[s+"_"+t]) for s in tracks for t in ("top", "bottom"))
    y /= 2*len(tracks)
    return complex(x, y)


def change(quiet, value):
    def middle(window):
        points = [value(r) for r in quiet if r["window"] == window]
        return complex(median(z.real for z in points), median(z.imag for z in points))
    return middle("post") - middle("pre")


def outline(quiet, rows, center, tracks=("left", "right")):
    offsets = {int(r["frame"]): midpoint(r, tracks)-complex(*center) for r in rows}
    # Express each measured centre in the stationary carpet frame again.
    d = change(quiet, lambda r: rot(float(r["yaw_deg"]))*offsets[int(r["frame"])])
    return offsets[0], d


def fitted(quiet, offset):
    def shift(r):
        translation = complex(float(r["right_px"]), float(r["down_px"]))
        return translation + (float(r["scale"])*rot(float(r["yaw_deg"]))-1)*offset
    return change(quiet, shift)


def radii(shift, estimate, yaw):
    # Necessary range for a fixed planar offset if only displacement norms are known.
    gain = abs(rot(yaw)-1)
    require(gain > 1e-8, "undefined offset without rotation")
    return abs(shift-estimate)/gain, (shift+estimate)/gain


def summarize(rows):
    scale = track_scale()
    ekf, phases, motion = read(EKF/"summary.csv"), read(EKF/"phases.csv"), read(VIDEO/"summary.csv")
    for filename, center, quiet in clips():
        clip = Path(filename).stem
        video, = (r for r in motion if r["clip"] == clip)
        run = "pivot_"+video["base"]
        baseline, = (r for r in ekf if r["run"] == run)
        samples = [r for r in phases if r["run"] == run]
        require(sorted(int(r["phase"]) for r in samples) == list(range(10)), "EKF phases")
        require(all(math.isfinite(float(r[c+"_"+axis+"_mm"])) for r in samples
                    for c in ("pc", "stm") for axis in ("x", "y")), "invalid EKF sample")
        peak = max(math.hypot(float(r[c+"_x_mm"]), float(r[c+"_y_mm"]))
                   for c in ("pc", "stm") for r in samples)
        shift = abs(fitted(quiet, 0))*scale
        yaw = float(video["video_deg"])
        require(abs(shift-float(video["shift_mm"])) < .0001
                and abs(shift-float(baseline["video_shift_mm"])) < .0001,
                "inconsistent video calibration")
        estimate = float(baseline["stm_shift_mm"])
        low, high = radii(shift, estimate, yaw)
        expected = [0] + [int(r["frame"]) for r in quiet]
        variants = []
        for band in BANDS:
            for threshold in THRESHOLDS:
                chosen = [r for r in rows if r["clip"] == clip and int(r["band"]) == band
                          and int(r["threshold"]) == threshold]
                require(sorted(int(r["frame"]) for r in chosen) == expected, "missing/duplicate edges")
                offset, d = outline(quiet, chosen, center)
                variants.append((abs(offset), abs(fitted(quiet, offset))*scale, abs(d)*scale))
                if (band, threshold) == NOMINAL:
                    measured = offset
                    direct = d
                    left, right = (abs(outline(quiet, chosen, center, (s,))[1])*scale
                                   for s in ("left", "right"))
        raw, transferred, independent = zip(*variants)
        values = dict(video_deg=yaw, video_mm=shift, ekf_mm=estimate, ekf_max_mm=peak,
                      frame0_dx_px=measured.real, frame0_dy_px=measured.imag,
                      max_offset_mm=max(raw)*scale,
                      transferred_mm=abs(fitted(quiet, measured))*scale,
                      transferred_min_mm=min(transferred), transferred_max_mm=max(transferred),
                      edge_dx_px=direct.real, edge_dy_px=direct.imag, edge_mm=abs(direct)*scale,
                      edge_min_mm=min(independent), edge_max_mm=max(independent),
                      left_tips_mm=left, right_tips_mm=right,
                      mm_per_px=scale, min_radius_mm=low, max_radius_mm=high, min_radius_px=low/scale,
                      gap_5px_mm=max(0., shift-peak-5*scale*abs(rot(yaw)-1)))
        require(all(math.isfinite(x) for x in values.values()), "invalid result")
        yield dict(clip=clip, run=run, duration_ms=int(baseline["duration_ms"]),
                   ref_x=center[0], ref_y=center[1],
                   **{k: round(v, 6) for k, v in values.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--measure", action="store_true", help="read both original local MOV files")
    args = parser.parse_args()
    rows = list(measure()) if args.measure else read(SAVED)
    results = list(summarize(rows))
    template = (HERE/"pivot_reference.html.in").read_text()
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out/"edges.csv", rows)
    write(args.out/"summary.csv", results)
    (args.out/"compare.html").write_text(template.replace("__ROWS__", json.dumps(results)))


if __name__ == "__main__":
    main()
