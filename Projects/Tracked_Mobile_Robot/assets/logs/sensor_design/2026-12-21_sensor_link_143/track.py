"""Offline measurements of IMG_3802 only. ROI positions are specific to this clip."""
import csv
import hashlib
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
S = 2160 / 960  # ROI coordinates refer to a 960-wide preview, front down
ORIGIN = np.array([250, 0], np.float32)
CENTER = np.array([381, 268], np.float32) * S - ORIGIN


def frame(cap):
    ok, image = cap.read()
    if not ok or image.shape != (3840, 2160, 3):
        raise ValueError('unexpected native frame')
    # OpenCV 4.6 on this PC displays this MOV upside down. Normalize to the preview.
    return cv.cvtColor(image[::-1, ::-1][:2440, 250:1860], cv.COLOR_BGR2GRAY)


def features(gray, rects, count, quality):
    mask = np.zeros_like(gray)
    for x1, y1, x2, y2 in rects:
        (a, b), (c, d) = np.rint(np.array([[x1, y1], [x2, y2]])*S - ORIGIN).astype(int)
        mask[b:d, a:c] = 255
    return cv.goodFeaturesToTrack(gray, count, quality, 6, mask=mask, blockSize=5).reshape(-1, 2)


def pitch(gray, a, b):
    """Period of consecutive pads in native pixels. Sum spectra across parallel scan lines."""
    start, end = np.array([a, b])*S - ORIGIN
    length = np.linalg.norm(end-start)
    dx, dy = (end-start)/length
    k, band = np.arange(int(length)), np.arange(-13, 14)[:, None]
    x = np.rint(start[0]+dx*k-dy*band).astype(int)
    y = np.rint(start[1]+dy*k+dx*band).astype(int)
    vals = gray[y, x].astype(float)
    power = (abs(np.fft.rfft(vals-vals.mean(axis=1, keepdims=True), n=8192, axis=1))**2).sum(axis=0)
    window = power[520:713]  # search periods from 11.5 to 15.75 pixels
    if window.max() < 4*float(np.median(window)):
        raise ValueError('weak pad pattern')
    return 8192 / (520 + np.argmax(window))


def edge_angle(gray, x1, x2, y0, sign, side=False):
    """Fit the straight plate edge, rejecting high contrast objects away from the edge."""
    if side:
        gray = gray.T
    ox, oy = ORIGIN[::-1] if side else ORIGIN
    x = np.arange(int(x1*S), int(x2*S))
    y, k = round(y0*S), round(12*S)
    arr = gray[y-k-int(oy):y+k+1-int(oy), x-int(ox)].astype(float)
    delta = sign*(arr[4:]-arr[:-4])
    idx = np.argmax(delta, axis=0)
    good = delta[idx, np.arange(x.size)] > 40
    pos = y-k+2+idx
    for tolerance in (3, 1.2, .8, .7):
        if good.sum() < 100:
            raise ValueError('insufficient edge support')
        m, c = np.polyfit(x[good], pos[good], 1)
        good &= abs(pos-(m*x+c)) < tolerance*S
    return np.degrees(np.arctan(m)) * (1 if side else -1)


def reference(gray, end):
    # The vertical offsets only locate search windows. They are not displacement inputs.
    board, plate, x = (369, 352, 11) if end else (0, 0, 0)
    return [
        pitch(gray, (275+x, 465+board), (351+x, 464+board)),
        pitch(gray, (390+x, 467+board), (535+x, 464+board)),
        pitch(gray, (218+x, 249+board), (350+x, 248+board)),
        edge_angle(gray, 211, 552, 538+plate, -1),
        # Only the exposed edge above the white NUCLEO board.
        edge_angle(gray, 64+plate, 239+plate, 170+(8 if end else 0), 1, True),
        edge_angle(gray, 33+plate, 490+plate, 583+x, -1, True),
    ]


def process():
    source = HERE/'raw/IMG_3802.MOV'
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if f'{digest}  raw/IMG_3802.MOV' not in (HERE/'raw.sha256').read_text().splitlines():
        raise ValueError('unexpected movie')
    cap = cv.VideoCapture(str(source))
    if (cap.get(cv.CAP_PROP_FPS), cap.get(cv.CAP_PROP_FRAME_COUNT)) != (30, 344):
        raise ValueError('unexpected frame sequence')
    gray = first = frame(cap)
    sets = {
        'pads': features(first, [(211,244,363,253), (272,455,355,475), (384,455,546,474),
                                 (547,388,561,468)], 200, .001),
        'body': features(first, [(183,24,571,523)], 320, .02),
        'tape': features(first, [(718,30,758,238), (733,780,777,1035)], 90, .02),
    }
    base = np.vstack(list(sets.values()))
    bounds = np.cumsum([0]+[len(points) for points in sets.values()])
    guess = base.copy()
    samples, refs = [], []
    for i in range(344):
        if i:
            gray = frame(cap)
            guess, ok, _ = cv.calcOpticalFlowPyrLK(
                first, gray, base, guess, winSize=(41, 41), maxLevel=1,
                flags=cv.OPTFLOW_USE_INITIAL_FLOW,
                criteria=(cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, 20, .015))
            if not np.all(ok):
                raise ValueError(f'lost feature at frame {i}')
        if i in (30, 285):
            refs.append([i, *reference(gray, i == 285)])
        # Decoder timestamps may be zero on trailing frames. Use frame number / nominal fps.
        row = [i, i/30]
        for lo, hi in zip(bounds, bounds[1:]):
            a, b = base[lo:hi], guess[lo:hi]
            fit, keep = cv.estimateAffinePartial2D(a, b, ransacReprojThreshold=3.2,
                                                   maxIters=800, confidence=.999)
            if fit is None or keep.sum() < .45*len(a):
                raise ValueError(f'weak motion support at frame {i}')
            pred = a @ fit[:, :2].T + fit[:, 2]
            shift = fit[:, :2] @ CENTER + fit[:, 2] - CENTER
            row.extend([*shift, np.degrees(np.arctan2(-fit[1,0], fit[0,0])),
                        np.linalg.norm(fit[0,:2]), int(keep.sum()), len(a)])
            b[keep.ravel() == 0] = pred[keep.ravel() == 0]
        samples.append(row)
    cap.release()
    for name, header, rows in [
        ('tracking', ['frame','video_s'] + [key+'_'+axis for key in sets
          for axis in ('dx_px','dy_px','turn_deg','scale','inliers','points')], samples),
        ('reference', ['frame','pitch_a_px','pitch_b_px','pitch_c_px',
                       'front_deg','side_a_deg','side_b_deg'], refs)
    ]:
        with (HERE/(name+'.csv')).open('w', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(header)
            writer.writerows([[round(float(v), 6) if not isinstance(v, int) else v for v in row] for row in rows])


if __name__ == '__main__':
    cv.setNumThreads(3)
    cv.setRNGSeed(143)
    process()
