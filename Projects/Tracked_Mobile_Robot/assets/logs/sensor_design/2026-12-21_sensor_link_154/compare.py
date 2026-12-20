"""Use the same encoder windows for both right-reverse series, without assuming USB capture."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.with_name('2026-12-21_sensor_link_153')
sys.path.insert(0, str(PREVIOUS))
from analyze import recover, require, telemetry


def trial(path):
    data = json.loads(path.read_text())
    meta, indexed = recover(data)
    require(meta['terminal'] == 'PASS' and meta['side'] == 2 and
            meta['signs'] == [-1] and not meta['pi'] and meta['run'] == 5, path.name)
    states = [x for _, x in data['states'] if x['sel'] == data['sel']]
    start, end = (next(x['edge'] for x in states if x['index'] == i) for i in (1, 2))
    require(states[0]['index'] == 0 and end - start == 5000, 'duration')
    base, final = (int(x['counts'][1]) for x in (states[0], states[-1]))
    require(all(int(x['counts'][0]) == 0 for x in states), 'left movement')
    points = telemetry(data, start, end, meta['value'])
    by_ms = {x['ms']: x for x in points}
    for r in indexed:
        x = by_ms[r[2]]
        require((r[6], r[8], r[10]) == (x['count_R'], x['cps_R'], x['pwm_R']), 'mismatch')
    require(set(by_ms) - {r[2] for r in indexed} <= {points[-1]['ms']}, 'interior gap')
    a, b = points[0], points[3]
    require(b['enc_ms'] - a['enc_ms'] == 300, 'initial window')
    steady = [-x['cps_R'] for x in points if x['ms'] >= 1000]
    require(len(steady) == 40 and min(steady) > 0, 'steady window')
    summary = dict(pm=meta['value'], session=data['session'], start_ms=start,
                   duration_ms=end-start, initial_from_ms=a['enc_ms'], initial_to_ms=b['enc_ms'],
                   initial_cps=round((a['count_R']-b['count_R'])/.3, 2),
                   mean_after_1s=mean(steady), peak_cps=max(-x['cps_R'] for x in points),
                   base=base, final=final, count_to_rest=final-base,
                   reports=len(points), indexed=len(indexed), result=meta['terminal'], source=path.name)
    return summary, points


def write(name, rows):
    with (HERE/name).open('w') as stream:
        out = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def main():
    runs = sorted((trial(p) for p in HERE.glob('motorbench-*.json')),
                  key=lambda pair: pair[0]['start_ms'])
    data = [x for x, _ in runs]
    require([x['pm'] for x in data] == [90, 100, 110, 120], 'order')
    require(all(a['final'] == b['base'] for a, b in zip(data, data[1:])), 'count gap')
    with (PREVIOUS/'summary.csv').open() as stream:
        old = {int(x['pm']): x for x in csv.DictReader(stream)}
    for x in data:
        prev = old[x['pm']]
        for key in ('initial_cps', 'mean_after_1s'):
            x['previous_' + key] = float(prev[key])
            x['delta_' + key] = round(x[key] - float(prev[key]), 2)
    write('comparison.csv', data)
    write('samples.csv', [x for _, points in runs for x in points])


if __name__ == '__main__':
    main()
