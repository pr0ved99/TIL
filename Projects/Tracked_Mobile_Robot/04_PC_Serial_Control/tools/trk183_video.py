"""Local optical timing from two MDD10A indicators. No serial or network access."""
import argparse
import csv
from fractions import Fraction
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np


def require(ok, message):
    if not ok:
        raise ValueError(message)


def colour(frame, centre, radius, power):
    x, y = np.rint(centre).astype(int)
    patch = frame[y-radius:y+radius+1, x-radius:x+radius+1]
    require(patch.shape[:2] == (2*radius+1,)*2, "indicator outside frame")
    b, g, r = patch.astype(np.int16).T
    score = g-b if power else r-np.maximum(b, g)
    top = max(4, radius*radius//4)
    return round(float(np.partition(score.ravel(), -top)[-top:].mean()), 3)


def track(path, spec):
    """Follow the driver using board details, excluding all three lamp patches."""
    points = np.float32([spec[k] for k in ('red_a', 'red_b', 'power')])
    first, last, radius = (spec[k] for k in ('first', 'last', 'radius'))
    require(0 <= first < last and 4 <= radius <= 64, 'invalid interval or radius')
    require(min(np.linalg.norm(a-b) for i,a in enumerate(points) for b in points[i+1:])
            > 3*radius, 'indicator regions too close')
    cap = cv.VideoCapture(str(path))
    try:
        for i in range(last+1):
            require(cap.grab(), f'missing frame {i}')
            if i < first:
                continue
            ok, frame = cap.retrieve()
            require(ok, f'decode frame {i}')
            gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
            if i == first:
                mask = np.zeros_like(gray)
                lo, hi = points.min(0)-3*radius, points.max(0)+3*radius
                cv.rectangle(mask, tuple(lo.astype(int)), tuple(hi.astype(int)), 255, -1)
                for p in points:
                    cv.circle(mask, tuple(p.astype(int)), 2*radius, 0, -1)
                start = cv.goodFeaturesToTrack(gray, 220, .01, 7, mask=mask)
                require(start is not None and len(start) >= 30, 'insufficient board detail')
                prev, centres, count = start, points, len(start)
            else:
                cur, valid, err = cv.calcOpticalFlowPyrLK(old, gray, prev, None,
                                                         winSize=(25,25), maxLevel=2)
                good = (valid.ravel() != 0) & (err.ravel() < 22)
                require(good.sum() >= 20, f'optical flow lost at {i}')
                fit, keep = cv.estimateAffinePartial2D(start[good], cur[good],
                                                       ransacReprojThreshold=3)
                require(fit is not None and keep.sum() >= max(20, len(start)*.4)
                        and .9 < np.linalg.norm(fit[0,:2]) < 1.1, f'rigid fit failed at {i}')
                count = int(keep.sum())
                centres = cv.transform(points[None], fit)[0]
                prev = cv.transform(start, fit)
                idx = np.flatnonzero(good)[keep.ravel() != 0]
                prev[idx] = cur[idx]
            old = gray
            scores = [colour(frame, p, radius, k == 2) for k,p in enumerate(centres)]
            yield [path.name, i, *scores, count, *np.round(centres.ravel(), 1)]
    finally:
        cap.release()


def intervals(signals):
    """Locate one pulse on both channels without consulting the expected duration."""
    require(len(signals) >= 24 and np.isfinite(signals).all(), 'missing LED data')
    red, green = signals[:, :2], signals[:, 2]
    require(green.min() >= max(60, .7*np.median(green)), 'power indicator lost')
    dark = np.median(red[:8], axis=0)
    bright = np.median(np.sort(red, axis=0)[-6:], axis=0)
    require(np.all(bright-dark >= 45), 'low red contrast')
    levels = (red-dark)/(bright-dark)
    edges = {}
    for percent in (25, 50, 75):
        mask = levels >= percent/100
        require(not mask[:8].any() and not mask[-8:].any(), 'missing dark reference')
        bounds = [np.flatnonzero(a[1:] != a[:-1])+1 for a in mask.T]
        require(all(len(b) == 2 and b[1]-b[0] >= 6 for b in bounds), 'ambiguous LED pulse')
        edges[percent] = np.array(bounds)
    require(np.array_equal(*edges[50]), 'lamps disagree')
    require(np.all(np.ptp(np.vstack(list(edges.values())), axis=0) <= 1),
            'unstable threshold')
    return edges, levels


def align(spec, clock, trial, rows):
    """Predict the falling edge from the rising edge, then check it independently."""
    name = spec['file']
    require(clock['source'] == name and clock['sha256'] == spec['sha256'], 'wrong clip')
    gaps = clock['presentation_gap_ticks']
    require(len(gaps) == 1 and next(iter(gaps.values())) == clock['frames']-1
            and clock['timescale_hz'] > 0, 'irregular video clock')
    dt = Fraction(1000 * int(next(iter(gaps))), clock['timescale_hz'])
    require(dt > 0 and 0 <= spec['first'] <= spec['last'] < clock['frames']
            and abs(float(dt) * clock['average_fps'] - 1000) < .01, 'frame interval')
    frames = list(range(spec['first'], spec['last']+1))
    require([int(r['frame']) for r in rows] == frames and
            all(r['file'] == name and int(r['inliers']) >= 20 for r in rows), 'bad coverage')
    edges, levels = intervals(np.array([[float(r[k]) for k in ('red_a','red_b','power')]
                                        for r in rows]))
    on, off = (int(i) + frames[0] for i in edges[50][0])
    key = f"trial-{trial['esp_boot']}-{trial['stm_boot']}-{trial['base']}.json"
    require(spec['trial'] == key, 'wrong trial')
    end = trial['stm_result']
    require(end and end['gd_base'] == trial['base'] and end['gd_outcome'] == 'track183'
            and end['gd_phase'] == 5 and end['gd_end'] == end['gd_off']
            and 0 < abs(end['gd_last_l_pm']) <= 900 and 0 < abs(end['gd_last_r_pm']) <= 900,
            'no paired output')
    messages = [e for e in trial['events'] if 'gd_reason' in e]
    require(len(messages) == 1 and all(messages[0].get(k) == v for k,v in end.items()),
            'inconsistent STM result')
    start, stop = end['gd_on'], end['gd_off']
    require(0 <= start < stop < 2**32, 'unsupported or wrapped clock')
    duration = stop-start
    observed = (off-on)*dt
    require(abs(observed-duration) <= dt, 'pulse duration differs by over one frame')
    # Do not calibrate the camera period to fit the requested or observed run.
    # The union keeps both bracketing pairs. No physical latency bound is implied.
    predicted = [on-1+duration/dt, on+duration/dt]
    consider = [math.floor(min(predicted[0], off-1)), math.ceil(max(predicted[1], off))]
    result = dict(file=name, trial=key, reason=end['gd_reason'], stm_on_ms=start,
                  ticks_per_frame=int(next(iter(gaps))), timescale_hz=clock['timescale_hz'],
                  stm_off_ms=stop, stm_duration_ms=duration, frame_ms=round(float(dt), 5),
                  on_pair=[on-1, on], off_pair=[off-1, off], bright_frames=off-on,
                  indicator_ms=round(float(observed), 3),
                  difference_ms=round(float(observed-duration), 3),
                  predicted_off_frames=[round(float(p), 3) for p in predicted],
                  review_frames=consider,
                  thresholds={str(p): (e+frames[0]).tolist() for p,e in edges.items()},
                  optical_latency_ms=None, stop_distance_mm=None)
    return result, levels


def frame_times(result, rows):
    """Propagate the rising pair only. Never use the falling frame to force a match."""
    dt = Fraction(1000 * result['ticks_per_frame'], result['timescale_hz'])
    for row in rows:
        i = int(row['frame'])
        times = [result['stm_on_ms'] + (i-start)*dt for start in reversed(result['on_pair'])]
        yield [result['file'], i, *(round(float(t), 3) for t in times),
               *(round(float(t-result['stm_off_ms']), 3) for t in times)]


def replay(directory, trials):
    specs = json.loads((directory/'clips.json').read_text())
    clocks = json.loads((directory/'timing.json').read_text())
    with (directory/'signals.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    names = {s['file'] for s in specs}
    require(names and len(names) == len(specs) == len({s['trial'] for s in specs})
            and names == set(clocks) == {r['file'] for r in rows}, 'record set mismatch')
    for spec in specs:
        trial = json.loads((trials/spec['trial']).read_text())
        part = [r for r in rows if r['file'] == spec['file']]
        result, levels = align(spec, clocks[spec['file']], trial, part)
        yield result, levels, part


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='clips.json, timing.json, signals.csv')
    parser.add_argument('trials', type=Path, help='directory containing trial-*.json')
    parser.add_argument('--frames', type=Path, help='conditional STM times per frame (CSV)')
    args = parser.parse_args()
    runs = list(replay(args.directory, args.trials))
    if args.frames:
        with args.frames.open('w', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(['file', 'frame', 'rise_stm_min_ms', 'rise_stm_max_ms',
                             'relative_off_min_ms', 'relative_off_max_ms'])
            for result, _, rows in runs:
                writer.writerows(frame_times(result, rows))
    print(json.dumps([r for r, _, _ in runs], indent=2))
