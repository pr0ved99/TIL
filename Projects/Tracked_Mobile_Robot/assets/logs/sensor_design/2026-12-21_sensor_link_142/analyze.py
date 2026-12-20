"""Compare video displacement and encoder travel. This does not align the two clocks."""
import csv
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / '2026-12-20_sensor_link_141'))
from measure import MM_PER_COUNT, measure
from ground119 import recover, metrics, require

START = slice(15, 60)
END = slice(260, 315)
PITCH_MM = 2.54


def relative(values):
    return values - np.median(values[START], axis=0)


def compare():
    path, = HERE.glob('ground119-*.json')
    data = json.loads(path.read_text())
    meta, reports = recover(data)
    board = measure(data)
    require((meta['boot'], meta['session'], meta['selection'], meta['terminal'], meta['arm'],
             meta['surface'], meta['goal'], meta['seconds'], meta['limit'], len(reports)) ==
            (681757189, 1, 1, 'PASS', 97214309, 'carpet', 400, 5, 2100, 47), 'trial')
    require(board['left_ct'] == 1756 and board['right_ct'] == 1775, 'counts')
    stats = metrics(reports, meta['goal'])
    obs = [json.loads(line)[1] for line in (HERE/'observations.jsonl').read_text().splitlines()]
    run, = [i for i, o in enumerate(obs) if o['state'] == 'ARMED']
    require(all(o['boot_id'] == meta['boot'] and o['encoder_valid'] and not o['stm_stale']
                for o in obs), 'separate observations')
    require(all((int(obs[-1][k+'_count'])-int(obs[run][k+'_count'])) == board[k+'_ct']
                for k in ('left','right')), 'independent count comparison')
    ref = np.loadtxt(HERE/'reference.csv', delimiter=',', skiprows=1)
    tr = np.genfromtxt(HERE/'tracking.csv', delimiter=',', names=True)
    require(np.array_equal(tr['frame'], np.arange(325)) and
            np.array_equal(ref[:,0], [30, 280]), 'video coverage')
    require(all(np.isfinite(tr[k]).all() for k in tr.dtype.names), 'tracking values')
    pitches = ref[:,1:4].flatten()
    scale = np.median(pitches)/PITCH_MM
    axes = ref[0,4:]
    axis = np.median(axes)
    heading = np.deg2rad(axis)
    forward = np.array([np.sin(heading), np.cos(heading)])
    left = np.array([np.cos(heading), -np.sin(heading)])

    def displacement(key):
        return relative(np.column_stack([tr[key+'_'+a+'_px']-tr['tape_'+a+'_px'] for a in ('dx','dy')]))

    def angle(key):
        return relative(tr[key+'_turn_deg']-tr['tape_turn_deg'])

    shift = displacement('pads')
    along = (shift @ forward) / scale
    side = (shift @ left) / scale
    final = np.median(along[END])
    turns = [np.median(angle(k)[END]) for k in ('pads', 'body')]
    turns.extend(ref[1,4:]-ref[0,4:])
    # Vary reference lines and local pitch readings, without claiming a confidence interval.
    x, y = np.median(shift[END], axis=0)
    theta = np.deg2rad(axes)
    lateral = (x*np.cos(theta)-y*np.sin(theta))/scale
    distance = (x*forward[0]+y*forward[1])*PITCH_MM/pitches
    start = int(np.flatnonzero(along > .3)[0])
    settled = int(np.flatnonzero(abs(along-final) > .3)[-1]+1)
    require(START.stop < start < settled < END.start, 'invalid reference windows')
    def bounds(a):
        return [float(np.min(a)), float(np.max(a))]

    record = dict(capture=path.name, encoder=board, correction_windows=stats,
                  nominal_constant_speed_mm=meta['goal']*meta['seconds']*MM_PER_COUNT,
                  video=dict(source='IMG_3801.MOV', fps=30, frames=len(tr),
                             px_per_mm=scale, axis_deg=axis, shift_px=[x,y], forward_mm=final,
                             forward_pitch_sensitivity_mm=bounds(distance),
                             lateral_left_mm=np.median(side[END]), lateral_axis_sensitivity_mm=bounds(lateral),
                             left_turn_deg=turns[0], turn_method_range_deg=bounds(turns),
                             min_inliers={k:int(min(tr[k+'_inliers'])) for k in ('pads','body','tape')},
                             tape_extent_px=[np.ptp(tr['tape_dx_px']), np.ptp(tr['tape_dy_px'])],
                             movement_threshold_mm=.3, first_above_frame=start, settled_band_frame=settled,
                             max_forward_frame=int(np.argmax(along)), max_forward_mm=max(along),
                             forward_minus_encoder_mm=final-board['track_mean_mm']),
                  synchronization=None, stop_distance_mm=None, stop_delay_ms=None)
    return record, tr['video_s'], along, side, angle('pads')


if __name__ == '__main__':
    result, sec, along, side, turns = compare()
    (HERE/'summary.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with (HERE/'motion.csv').open('w',newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['video_s','forward_mm','left_mm','turn_left_deg'])
        out.writerows(np.column_stack([sec, along, side, turns]).round(4))
