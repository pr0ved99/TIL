"""Offline measurements of IMG_3801 only. ROI positions are specific to this clip."""
import csv
import hashlib
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
S = 2160 / 1024  # ROI coordinates refer to a 1024-wide preview, front down
ORIGIN = np.array([920, 640], np.float32)
CENTER = np.array([655, 600], np.float32) * S - ORIGIN


def frame(cap):
    ok, image = cap.read()
    if not ok or image.shape != (3840, 2160, 3):
        raise ValueError('unexpected native frame')
    # OpenCV 4.6 on this PC displays this MOV upside down. Normalize to the preview.
    return cv.cvtColor(image[::-1, ::-1][640:2260, 920:1860], cv.COLOR_BGR2GRAY)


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
    k, band = np.arange(int(length)), np.arange(-8, 9)[:, None]
    x = np.rint(start[0]+dx*k-dy*band).astype(int)
    y = np.rint(start[1]+dy*k+dx*band).astype(int)
    vals = gray[y, x].astype(float)
    power = (abs(np.fft.rfft(vals-vals.mean(axis=1, keepdims=True), n=8192, axis=1))**2).sum(axis=0)
    window = power[1024:1420]  # search periods from 5.77 to 8 pixels
    if window.max() < 4*float(np.median(window)):
        raise ValueError('weak pad pattern')
    return 8192 / (1024 + np.argmax(window))


def edge_angle(gray, x1, x2, y0, sign, side=False):
    """Fit the straight plate edge, rejecting high contrast objects away from the edge."""
    if side:
        gray = gray.T
    ox, oy = ORIGIN[::-1] if side else ORIGIN
    x = np.arange(int(x1*S), int(x2*S))
    y, k = round(y0*S), round(8*S)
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
    board, plate, x = (196, 186, 4.3) if end else (0, 0, 0)
    return [
        pitch(gray, (598, 707+board), (649, 706+board)),
        pitch(gray, (670, 706+board), (749, 704+board)),
        pitch(gray, (575, 587+board), (644, 586+board)),
        edge_angle(gray, 570, 752, 744+plate, -1),
        edge_angle(gray, 473+plate, 720+plate, 550+x, 1, True),
        edge_angle(gray, 477+plate, 727+plate, 773+x, -1, True),
    ]


def process():
    source = HERE/'raw/IMG_3801.MOV'
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if f'{digest}  raw/IMG_3801.MOV' not in (HERE/'raw.sha256').read_text().splitlines():
        raise ValueError('unexpected movie')
    cap = cv.VideoCapture(str(source))
    if (cap.get(cv.CAP_PROP_FPS), cap.get(cv.CAP_PROP_FRAME_COUNT)) != (30, 325):
        raise ValueError('unexpected frame sequence')
    gray = first = frame(cap)
    sets = {
        'pads': features(first, [(575,584,660,591), (585,697,653,713), (671,699,755,710),
                                 (754,662,764,709)], 200, .001),
        'body': features(first, [(552,455,764,729)], 320, .02),
        'tape': features(first, [(803,315,830,408), (815,965,845,1050)], 90, .02),
    }
    base = np.vstack(list(sets.values()))
    bounds = np.cumsum([0]+[len(points) for points in sets.values()])
    guess = base.copy()
    samples, refs = [], []
    for i in range(325):
        if i:
            gray = frame(cap)
            guess, ok, _ = cv.calcOpticalFlowPyrLK(
                first, gray, base, guess, winSize=(29, 29), maxLevel=1,
                flags=cv.OPTFLOW_USE_INITIAL_FLOW,
                criteria=(cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, 20, .015))
            if not np.all(ok):
                raise ValueError(f'lost feature at frame {i}')
        if i in (30, 280):
            refs.append([i, *reference(gray, i == 280)])
        # Decoder timestamps may be zero on trailing frames. Use frame number / nominal fps.
        row = [i, i/30]
        for lo, hi in zip(bounds, bounds[1:]):
            a, b = base[lo:hi], guess[lo:hi]
            fit, keep = cv.estimateAffinePartial2D(a, b, ransacReprojThreshold=1.7,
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
    cv.setRNGSeed(142)
    process()
