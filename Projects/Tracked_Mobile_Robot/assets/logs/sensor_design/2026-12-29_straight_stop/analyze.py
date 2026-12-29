"""Compare visible MDD10A transitions and vehicle position on the video clock only."""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
# Same reference windows as each original analyze.py (exclusive upper bounds).
WINDOWS = {142: (60, 315), 143: (55, 320)}
FPS = 30


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    data = np.genfromtxt(path, delimiter=',', names=True)
    require(all(np.isfinite(data[name]).all() for name in data.dtype.names), path.name)
    return data


def transitions(scores):
    """One pulse on each red channel. Reject cuts, repeats and loss of power."""
    require(np.isfinite(scores).all(), 'missing colour score')
    red, power = scores[:, :2], scores[:, 2]
    dark = np.median(red[:40], axis=0)
    drive = np.median(red[105:190], axis=0)
    require(np.all(drive - dark > 40), 'insufficient red contrast')
    require(power.min() > .75 * np.median(power[105:190]) > 60, 'power indicator lost')
    normalized = (red - dark) / (drive - dark)
    edges = {}
    for percent in (25, 50, 75):
        active = normalized >= percent / 100
        changes = [np.flatnonzero(a[1:] != a[:-1]) + 1 for a in active.T]
        require(not active[[0, -1]].any() and all(len(c) == 2 for c in changes),
                'ambiguous indicator pulse')
        edges[percent] = np.array(changes).tolist()
    left, right = edges[50]
    require(left == right and abs(left[1]-left[0]-5*FPS) <= 1,
            'disagreeing lamps or timing')
    return edges, normalized


def position(track, video, key, start_end):
    # Use the same starting heading and local board pitch as in the source runs.
    diff = np.column_stack([track[f'{key}_d{a}_px'] - track[f'tape_d{a}_px'] for a in 'xy'])
    theta = np.deg2rad(video['axis_deg'])
    diff -= np.median(diff[15:start_end], axis=0)
    return (diff @ [np.sin(theta), np.cos(theta)]) / video['px_per_mm']


def measure(forward, edge, end):
    final = float(np.median(forward[260:end]))
    peak = int(edge - 1 + np.argmax(forward[edge-1:]))
    outside = np.flatnonzero(abs(forward-final) > .3)
    require(len(outside) and edge <= peak < 260 and edge <= outside[-1] < 259,
            'no resolved peak or no settled tail')
    return dict(peak_frame=peak, final_band_frame=int(outside[-1]+1),
                final_mm=round(final, 4),
                peak_minus_final_mm=round(float(forward[peak]-final), 4),
                tail_span_mm=round(float(np.ptp(forward[260:])), 4),
                by_reference=[dict(frame=i, forward_mm=round(float(forward[i]), 4),
                                   to_peak_mm=round(float(forward[i:].max()-forward[i]), 4),
                                   to_final_mm=round(float(final-forward[i]), 4))
                              for i in range(edge-1, edge+2)])


def analyze(run, led):
    source = HERE.parent / f'2026-12-21_sensor_link_{run}'
    meta = json.loads((source/'summary.json').read_text())
    video, encoder = meta['video'], meta['encoder']
    require((video['fps'], encoder['surface'], encoder['goal_cps'], encoder['seconds'],
             encoder['result']) == (FPS, 'carpet', 400, 5, 'PASS'), 'wrong trial')
    track, motion = (read_csv(source/name) for name in ('tracking.csv', 'motion.csv'))
    frames = np.arange(video['frames'])
    require(np.array_equal(led['frame'], frames) and np.array_equal(track['frame'], frames)
            and len(motion) == len(frames), 'frame sequence')
    for data, decimals in ((track, 6), (motion, 4)):
        require(np.array_equal(data['video_s'], np.round(frames/FPS, decimals)), 'clock mismatch')
    scores = np.column_stack([led[k] for k in ('red_image_left','red_image_right','green_power')])
    edges, red = transitions(scores)
    on, edge = edges[50][0]
    start_end, end = WINDOWS[run]
    positions = {k: position(track, video, k, start_end) for k in ('pads', 'body')}
    require(np.allclose(positions['pads'], motion['forward_mm'], rtol=0, atol=.0001),
            'source position mismatch')
    measures = {k: measure(p, edge, end) for k, p in positions.items()}
    require(measures['pads']['peak_frame'] == video['max_forward_frame'] and
            measures['pads']['final_band_frame'] == video['settled_band_frame'],
            'original measurements disagree')
    result = dict(run=run, source=video['source'], frames=len(frames), fps=FPS,
                  red_edges_by_percent=edges, on_frames=edge-on,
                  min_power_ratio=round(float(scores[:, 2].min()/np.median(scores[105:190, 2])), 3),
                  **measures, stm32_off_frame=None, stop_distance_mm=None, stop_delay_ms=None)
    return result, red, positions


def process():
    led = read_csv(HERE / 'led.csv')
    require(set(led['run']) == set(WINDOWS), 'unexpected run')
    return [analyze(run, led[led['run'] == run]) for run in WINDOWS]


if __name__ == '__main__':
    results = [result for result, _, _ in process()]
    (HERE/'summary.json').write_text(json.dumps(results, indent=2) + '\n')
