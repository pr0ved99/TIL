"""Extract indicator colour scores from the two original, local-only MOV files."""
import csv
import hashlib
import json
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
# Original track.py pivot (full sensor space), frame 170 indicator centres
# on a 768-wide, front-down preview (image left, image right, power), ROI radius.
REGIONS = {
    142: ((655, 600), 1024, [(474, 442), (518, 442), (513, 504)], 12),
    143: ((381, 268), 960, [(257, 235), (342, 235), (335, 359)], 21),
}


def offsets(track, run):
    pivot, width, centres, _ = REGIONS[run]
    pos = np.array(pivot) * (2160 / width) + np.column_stack(
        (track['pads_dx_px'], track['pads_dy_px']))
    delta = np.array(centres) * (2160 / 768) - pos[170]
    theta = -np.deg2rad(track['pads_turn_deg'] - track['pads_turn_deg'][170])
    scale = track['pads_scale'] / track['pads_scale'][170]
    for origin, a, s in zip(pos, theta, scale):
        c, t = np.cos(a), np.sin(a)
        yield np.rint(origin + s * delta @ [[c, t], [-t, c]]).astype(int)


def score(frame, point, radius, green=False):
    x, y = point
    roi = frame[y-radius:y+radius+1, x-radius:x+radius+1]
    if roi.shape[:2] != (2 * radius + 1,) * 2:
        raise ValueError('indicator outside frame')
    b, g, r = roi.astype(np.int16).T
    excess = g - b if green else r - np.maximum(b, g)
    # The brightest pixels may clip to white. Use the strongest colour excess.
    n = round(radius ** 2 / 4)
    return round(float(np.partition(excess.ravel(), -n)[-n:].mean()), 3)


def read(run, timing):
    base = HERE.parent / f'2026-12-21_sensor_link_{run}'
    meta = json.loads((base / 'summary.json').read_text())['video']
    path = base / 'raw' / meta['source']
    count = meta['frames']
    if (timing['source'] != path.name or
            hashlib.sha256(path.read_bytes()).hexdigest() != timing['sha256'] or
            timing['frames'] != count or timing['timescale_hz'] != 600 or
            timing['presentation_gap_ticks'] != {'20': count - 1}):
        raise ValueError(f'{run} raw or time base mismatch')
    track = np.genfromtxt(base / 'tracking.csv', delimiter=',', names=True)
    if not np.array_equal(track['frame'], np.arange(count)):
        raise ValueError('incomplete tracking')
    cap = cv.VideoCapture(str(path))
    radius = REGIONS[run][-1]
    try:
        for i, points in enumerate(offsets(track, run)):
            ok, frame = cap.read()
            if not ok or frame.shape != (3840, 2160, 3):
                raise ValueError(f'{run} unexpected image at {i}')
            front_down = frame[::-1, ::-1]
            yield [run, i, *(score(front_down, p, radius, j == 2)
                             for j, p in enumerate(points))]
        if cap.read()[0]:
            raise ValueError('extra frames')
    finally:
        cap.release()


if __name__ == '__main__':
    cv.setNumThreads(2)
    timing = json.loads((HERE.parent / '2026-12-21_sensor_link_143/timing.json').read_text())
    rows = [row for run in REGIONS for row in read(run, timing[run-142])]
    with (HERE / 'led.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['run', 'frame', 'red_image_left', 'red_image_right', 'green_power'])
        writer.writerows(rows)
