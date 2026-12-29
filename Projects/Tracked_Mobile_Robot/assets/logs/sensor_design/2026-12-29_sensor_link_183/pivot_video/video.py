"""Measure the two fixed-camera clips against the carpet. Offline only."""
import csv
import hashlib
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
# Track envelope midpoint on frame 0, then pre/post windows and motion frames.
# Half-resolution coordinates, origin upper left. Frame numbers start at 0.
CLIPS = {
    "IMG_0457.mov": ((546, 973), [20, 50, 80, 120], range(150, 232, 2), [260, 300, 350, 400]),
    "IMG_0458.MOV": ((576, 993), [10, 30, 50, 65], range(72, 206, 2), [230, 270, 320, 380]),
}


def transform(a, b, threshold):
    m, keep = cv.estimateAffinePartial2D(a, b, ransacReprojThreshold=threshold)
    if m is None:
        raise ValueError("similarity fit failed")
    residual = np.linalg.norm(a @ m[:, :2].T + m[:, 2] - b, axis=1)
    return m, int(keep.sum()), np.median(residual[keep.ravel() > 0])


def pose(m, center):
    dx, dy = m @ [*center, 1] - center
    return np.degrees(np.arctan2(-m[1, 0], m[0, 0])), dx, dy


def features(gray, center=None):
    # Never use tread landmarks for the rigid-body fit.
    x, y = center or (540, 980)
    w, h = (185, 240) if center else (420, 440)
    roi = gray[y-h:y+h, x-w:x+w]
    points, desc = cv.SIFT_create(contrastThreshold=0.03).detectAndCompute(roi, None)
    return np.float32([p.pt for p in points]) + np.float32([x-w, y-h]), desc


def carpet(gray):
    return cv.convertScaleAbs(cv.subtract(gray, 17), alpha=5)


def estimate(ref, scene, landmarks, gray, center, quiet):
    tracked, status, err = cv.calcOpticalFlowPyrLK(
        scene, carpet(gray), landmarks, None, winSize=(31, 31), maxLevel=1)
    good = (status.ravel() > 0) & (err.ravel() < 20)
    cam, bg_n, bg_err = transform(landmarks[good], tracked[good], 1.5)
    p, f = ref
    q, g = features(gray)
    matches = [i for i, j in cv.BFMatcher().knnMatch(f, g, k=2) if i.distance < .72*j.distance]
    a = p[[i.queryIdx for i in matches]]
    b = q[[i.trainIdx for i in matches]]
    # Remove camera motion before fitting the chassis. No frame-to-frame accumulation.
    b = cv.transform(b[None], cv.invertAffineTransform(cam))[0]
    m, n, error = transform(a, b, 2)
    yaw, dx, dy = pose(m, center)
    bg_yaw, bg_dx, bg_dy = pose(cam, center)
    row = dict(yaw_deg=yaw, right_px=dx, down_px=dy, scale=np.linalg.norm(m[:, 0]),
               body_inliers=n, body_res_px=error, bg_inliers=bg_n, bg_res_px=bg_err,
               bg_deg=bg_yaw, bg_right_px=bg_dx, bg_down_px=bg_dy)
    if bg_n < 30 or n < 50 or error > 1.5 or bg_err > 1:
        raise ValueError(row)
    if quiet:
        for key, mask in (("top", a[:, 1] < center[1]-20), ("bottom", a[:, 1] > center[1]+20)):
            part, count, _ = transform(a[mask], b[mask], 2)
            if count < 40:
                raise ValueError("insufficient stationary matches")
            for field, value in zip(("deg", "right_px", "down_px"), pose(part, center)):
                row[key + "_" + field] = value
    return row


def measure(path, center, before, sweep, after):
    video = cv.VideoCapture(str(path))
    if video.get(cv.CAP_PROP_FPS) != 30:
        raise ValueError("unexpected frame rate")
    samples = {0, *before, *sweep, *after}
    try:
        for i in range(max(samples)+1):
            if not video.grab():
                raise ValueError(f"missing frame {i}")
            if i not in samples:
                continue
            ok, frame = video.retrieve()
            if not ok or frame.shape[:2] != (3840, 2160):
                raise ValueError("check MOV orientation support")
            gray = cv.resize(cv.cvtColor(frame, cv.COLOR_BGR2GRAY), (1080, 1920),
                             interpolation=cv.INTER_AREA)
            if i == 0:
                ref, scene = features(gray, center), carpet(gray)
                mask = np.zeros_like(gray)
                mask[15:447, 15:1065] = mask[1540:1890, 15:1065] = 255
                pts = cv.goodFeaturesToTrack(scene, 180, .035, 25, mask=mask, blockSize=7)
                continue
            window = "pre" if i in before else "post" if i in after else "sweep"
            result = estimate(ref, scene, pts.reshape(-1, 2), gray, center, window != "sweep")
            yield dict(clip=path.stem, frame=i, window=window,
                       **{key: round(float(v), 5) if not isinstance(v, int) else v
                          for key, v in result.items()})
    finally:
        video.release()


if __name__ == "__main__":
    cv.setNumThreads(3)
    sums = {name: digest for digest, name in
            (line.split() for line in (HERE / "raw.sha256").read_text().splitlines())}
    results = []
    for filename, args in CLIPS.items():
        path = HERE / "raw" / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != sums["raw/" + filename]:
            raise ValueError("unexpected clip")
        results.extend(measure(path, *args))
        print(results[-1], flush=True)
    with (HERE / "video.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
