"""Compare runs without equating STM time with movie time."""
import csv
import json

import numpy as np

from analyze import HERE, MM_PER_COUNT, measure, metrics, recover, require
from measure import read_reports, counts
from timing import PREVIOUS


def runs():
    movie_info = json.loads((HERE/'timing.json').read_text())
    for folder, timing in zip([PREVIOUS, HERE], movie_info, strict=True):
        result = json.loads((folder/'summary.json').read_text())
        vid = result['video']
        require(vid['source'] == timing['source'] and vid['fps'] == timing['average_fps'] == 30
                and vid['frames'] == timing['frames']
                and timing['presentation_gap_ticks'] == {'20': vid['frames']-1}
                and timing['timescale_hz'] == 600, 'time base')
        motion = np.genfromtxt(folder/'motion.csv', names=True, delimiter=',')
        require(np.allclose(motion['video_s'], np.arange(vid['frames']) / 30, atol=.000051),
                'frame order')
        log = json.loads((folder/result['capture']).read_text())
        meta, rows = recover(log)
        require(measure(log) == result['encoder'] and meta['final_zero_confirmed']
                and (meta['surface'], meta['goal'], meta['seconds'], meta['limit'], meta['terminal'],
                     len(rows)) == ('carpet', 400, 5, 2100, 'PASS', 47), 'matching ground trial')
        require(metrics(rows, 400) == result['correction_windows'], 'PI summary')
        reports = read_reports(log)
        clock = np.array([t['encoder_t_ms']-meta['first_ms'] for t in reports])
        ct = np.array([counts(t) for t in reports])
        require(clock[0] <= 0 and clock[-1] >= 5000 and max(np.diff(clock)) <= 110, 'coverage')
        # The counts straddle whole seconds. Interpolate only on the encoder sample clock.
        bins = np.arange(6)*1000
        interpolated = np.column_stack([np.interp(bins, clock, count) for count in ct.T])
        cps = np.diff(interpolated, axis=0)
        distance = cps.mean(axis=1)*MM_PER_COUNT
        yield folder.name[-3:], result, motion, cps, distance


if __name__ == '__main__':
    with (HERE/'seconds.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['run', 'stm_start_ms','stm_end_ms','left_avg_cps','right_avg_cps',
                         'both_avg_cps','track_mm','shortfall_vs_400_mm'])
        for run, result, _, cps, distance in runs():
            for i, ((left, right), mm) in enumerate(zip(cps, distance)):
                writer.writerow([run, i*1000, (i+1)*1000, *np.round(
                    [left, right, (left+right)/2, mm, 400*MM_PER_COUNT-mm], 3)])
