"""Track fixed landmarks in the original 4K frames of IMG_0459. No hardware I/O."""
import csv
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / '2026-12-21_sensor_link_143'))
from timing import inspect
sys.path.insert(0, str(ROOT.parents[4]/'04_PC_Serial_Control/tools'))
from trk183_video import track

# Full-resolution image coordinates on frame 100. Front is down in the recording.
CENTER = np.array([1080., 792.])
REGIONS = {
    'board': [(1088, 1070, 1446, 1129), (1453, 625, 1475, 1110),
              (1110, 686, 1428, 951), (756, 1013, 879, 1034)],
    'body': [(714, 575, 1440, 1120), (900, 150, 1240, 570)],
    'plate': [(722, 1171, 1458, 1298), (660, 1060, 698, 1260)],
    # Exclude the moving tracks and every cable. Use stationary carpet specks.
    'carpet': [(50, 1840, 2110, 2550), (58, 1100, 362, 1840), (1810, 1200, 2110, 1840)]
}


def pitch(gray, x, y, n, vertical=False):
    """Locate the strongest periodic spacing on parallel lines along a row of pads."""
    if vertical:
        gray, x, y = gray.T, y, x
    values = gray[y-6:y+7, x:x+n].astype(float)
    values -= values.mean(axis=1, keepdims=True)
    spectrum = (abs(np.fft.rfft(values*np.hanning(n), n=8192, axis=1))**2).sum(axis=0)
    k = 500 + np.argmax(spectrum[500:780])
    if spectrum[k] < 3*np.median(spectrum[400:900]):
        raise ValueError('ambiguous pad spacing')
    return 8192/k


def references(gray, frame):
    # Search regions only. The offsets do not enter any displacement calculation.
    y = 0 if frame == 100 else 226
    periods = [pitch(gray, 1091, 1118+y, 339), pitch(gray, 1218, 927+y, 189),
               pitch(gray, 1465, 985+y, 121, True), pitch(gray, 1465, 639+y, 98, True)]
    # Lower leading edge of the light metal plate.
    lower = 1302 + (0 if frame == 100 else 205)
    band = gray[lower-13:lower+14, 710:1450].astype(float)
    grad = band[:-2] - band[2:]
    row = grad.argmax(axis=0)
    use = (grad.max(axis=0) > 35) & (abs(row-np.median(row)) < 4)
    if use.sum() < 300:
        raise ValueError('plate edge not visible')
    slope = np.polyfit(np.flatnonzero(use), row[use], 1)[0]
    return [frame, *periods, -np.degrees(np.arctan(slope))]


def points(img, regions, carpet):
    mask = np.zeros_like(img)
    for x, y, u, v in regions:
        mask[y:v, x:u] = 255
    pts = cv.goodFeaturesToTrack(img, 240, .012, 26 if carpet else 9, mask=mask, blockSize=7)
    if pts is None or len(pts) < 30:
        raise ValueError('insufficient texture')
    return pts.reshape(-1, 2)


def fit(first, gray, original, guess, carpet):
    # Compare directly to the same initial frame. Reuse the last fit only as a search seed.
    curr, status, error = cv.calcOpticalFlowPyrLK(
        first, gray, original, guess, winSize=(41, 41), maxLevel=1,
        flags=cv.OPTFLOW_USE_INITIAL_FLOW,
        criteria=(cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, 24, .008))
    ok = (status.ravel() > 0) & (error.ravel() < 25)
    a, b = original[ok], curr[ok]
    m, keep = cv.estimateAffinePartial2D(a, b, ransacReprojThreshold=1.5 if carpet else 3)
    if m is None or keep.sum() < max(24, .40*len(original)):
        raise ValueError(f'weak fit {keep.sum() if m is not None else 0}/{len(original)}')
    pred = original @ m[:, :2].T + m[:, 2]
    good = np.flatnonzero(ok)[keep.ravel() > 0]
    residual = np.linalg.norm(pred[good]-curr[good], axis=1)
    guess[:] = pred
    return m, len(good), np.median(residual)


def process():
    path = ROOT/'raw/IMG_0459.MOV'
    clock = inspect(ROOT, path.name)
    if (clock['frames'], clock['timescale_hz'], clock['presentation_gap_ticks']) != (533, 600, {20:532}):
        raise ValueError('check clip timing')
    cv.setNumThreads(3)
    cv.setRNGSeed(183)
    spec, = json.loads((ROOT/'clips.json').read_text())
    if spec['sha256'] != clock['sha256'] or spec['file'] != path.name:
        raise ValueError('check clip identity')
    # Preserve the first (asymmetric) analysis interval for comparison with signals.csv.
    with (ROOT/'wide.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['file','frame','red_a','red_b','power','inliers','ax','ay','bx','by','px','py'])
        writer.writerows(track(path, dict(spec, last=260)))
    cv.setRNGSeed(183)
    movie = cv.VideoCapture(str(path))
    rows, refs = [], []
    try:
        for i in range(301):
            if not movie.grab():
                raise ValueError('missing frame')
            if i < 100:
                continue
            ok, frame = movie.retrieve()
            if not ok or frame.shape[:2] != (3840, 2160):
                raise ValueError('MOV orientation or size')
            gray = cv.cvtColor(frame[:2600], cv.COLOR_BGR2GRAY)
            enhanced = cv.convertScaleAbs(cv.subtract(gray, 17), alpha=5)
            if i in (100, 225):
                refs.append(references(gray, i))
            if i == 100:
                base = {k: enhanced if k == 'carpet' else gray[:1650] for k in REGIONS}
                original = {k: points(base[k], v, k == 'carpet') for k, v in REGIONS.items()}
                guess = {k: p.copy() for k, p in original.items()}
            row = [i]
            for k in ['carpet', 'board', 'body', 'plate']:
                bg = k == 'carpet'
                m, n, err = fit(base[k], enhanced if bg else gray[:1650], original[k], guess[k], bg)
                if bg:
                    inv = cv.invertAffineTransform(m)
                else:
                    m = inv @ np.vstack([m, [0, 0, 1]])
                delta = m @ [*CENTER, 1] - CENTER
                row.extend([*delta, -np.degrees(np.arctan2(m[1, 0], m[0, 0])),
                            n, len(original[k]), err])
            rows.append(row)
    finally:
        movie.release()
    for file, header, data in [
        ('reference', ['frame','lower_x','middle_x','lower_y','upper_y','front_deg'], refs),
        ('tracking', ['frame']+[f'{k}_{var}' for k in ('carpet','board','body','plate')
         for var in ('dx','dy','deg','inliers','points','residual')], rows)
    ]:
        with (ROOT/(file+'.csv')).open('w', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(header)
            writer.writerows([[round(float(x), 6) if isinstance(x, np.floating) else x for x in r]
                              for r in data])


if __name__ == '__main__':
    process()
