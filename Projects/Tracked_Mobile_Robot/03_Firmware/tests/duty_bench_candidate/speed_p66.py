"""SENSOR-LINK 66: offline, moving-track, equal-reference P control experiment.

No device interface. Static curves are inferred from recordings, dynamics are
assumptions. The initial state is already rolling. Never extrapolate to rest.
"""
import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from math import exp, floor, isfinite
from pathlib import Path
from statistics import mean, median

from compare_speed65 import OUT as PRIOR, BASE, PREFIX, source, write
from levels import samples

OUT = BASE / (PREFIX + '66')
DT = 0.1
DUTIES = tuple(range(60, 80))
GAINS = (0.0, 0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3)
PROFILE = (300, 320, 280, 300)
TICKS = 30
TAUS = (50, 150, 300)
DELAYS = (0, 1)
FITS = ('all', 'even', 'odd')
# Consistent with the sign of the signed vehicle-frame encoder counts.
RUNS = {'F': (1, '52/live2', '54/board/bench04', '54/board/bench05'),
        'B': (-1, '53/run01', '54/board/bench08', '54/board/bench10')}


def read(path):
    with path.open(encoding='utf-8', newline='') as src:
        return list(csv.DictReader(src))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_points(run, sign, active):
    rows = [r for _, r in samples([source(run)])
            if abs(r[active[0] + '_pwm']) in DUTIES]
    require(len(rows) == len(DUTIES) * 10, f'{run}: unexpected sample count')
    require(len({(x['boot_id'], x['encoder_arm_seq'], x['drop'], x['err']) for x in rows}) == 1,
            f'{run}: session or error counter changed')
    for i, x in enumerate(rows):
        require(x['state'] == 'ARMED' and x['encoder_valid'] and x['encoder_arm_valid']
                and x['stm_connected'] and 0 <= x['stm_t_ms'] - x['encoder_t_ms'] <= 5,
                f'{run}: untrusted sample {i}')
        if i:
            last = rows[i - 1]
            require(x['tel_count'] == last['tel_count'] + 1
                    and x['stm_t_ms'] - last['stm_t_ms'] == 100
                    and 95 <= x['encoder_t_ms'] - last['encoder_t_ms'] <= 105,
                    f'{run}: time or telemetry gap at {i}')
        for side in ('left', 'right'):
            if side in active:
                require(x[side + '_pwm'] == sign * (79 - i // 10)
                        and x[side + '_cps'] * sign > 0, f'{run}: unexpected drive at {i}')
                if i:
                    require(sign * (int(x[side + '_count']) - int(last[side + '_count'])) > 0,
                            f'{run}: unexpected count at {i}')
            else:
                require(x[side + '_pwm'] == x[side + '_cps'] == 0
                        and x[side + '_count'] == rows[0][side + '_count'],
                        f'{run}: idle side changed at {i}')
    return rows


def tail_rate(points, side, sign):
    a, b = points[4], points[9]
    count = sign * (int(b[side + '_count']) - int(a[side + '_count']))
    return 1000 * count / (b['encoder_t_ms'] - a['encoder_t_ms'])


def recover():
    fingerprints = {x['run']: x['sha256'] for x in read(PRIOR / 'sources.csv')}
    old = {(x['group'], int(x['duty_pm'])): x for x in read(PRIOR / 'pairs.csv')}
    integrals = {x['run']: x for x in read(PRIOR / 'cumulative.csv')}
    levels, raw_summary = [], []
    for direction, (sign, dual, left, right) in RUNS.items():
        for run in (dual, left, right):
            require(sha256(source(run).read_bytes()).hexdigest() == fingerprints[run],
                    f'{run}: input changed since SENSOR-LINK 65')
        both = checked_points(dual, sign, ('left', 'right'))
        solo = [checked_points(left, sign, ('left',)), checked_points(right, sign, ('right',))]
        diffs = [sign * (r['right_cps'] - r['left_cps']) for r in both]
        counts = [sign * (int(both[-1][k]) - int(both[0][k])) for k in ('left_count', 'right_count')]
        require(counts == [int(integrals[dual][k]) for k in ('L_delta', 'R_delta')],
                f'{dual}: different total')
        raw_summary.append(dict(run=dual, direction=direction, n=len(both),
                                tel_start=both[0]['tel_count'], tel_end=both[-1]['tel_count'],
                                dt_ms=both[-1]['encoder_t_ms'] - both[0]['encoder_t_ms'],
                                L_delta=counts[0], R_delta=counts[1],
                                mean_gap_abs=mean(map(abs, diffs)), median_gap_abs=median(map(abs, diffs)),
                                mean_R_minus_L=mean(diffs), max_gap_abs=max(map(abs, diffs))))
        for i, pm in enumerate(reversed(DUTIES)):
            section = slice(10 * i, 10 * i + 10)
            record = dict(direction=direction, duty_pm=sign * pm)
            for j, side in enumerate(('left', 'right')):
                for group, stream, label in [('54', solo[j], 'single'), ('both', both, 'dual')]:
                    value = tail_rate(stream[section], side, sign)
                    col = 'LR'[j]
                    require(value == float(old[group + direction, sign * pm][col]),
                            f'{direction} {pm}: different rate')
                    record[label + '_' + col] = value
            levels.append(record)
    return levels, raw_summary


@dataclass(frozen=True)
class Line:
    slope: float
    intercept: float

    def rate(self, pm):
        return self.intercept + self.slope * pm

    def inverse(self, rate):
        return (rate - self.intercept) / self.slope


def fit(data, col):
    x = [abs(row['duty_pm']) for row in data]
    y = [row[col] for row in data]
    xm, ym = mean(x), mean(y)
    slope = sum((a - xm) * (b - ym) for a, b in zip(x, y)) / sum((a - xm)**2 for a in x)
    require(slope > 0, 'non-increasing curve')
    return Line(slope, ym - slope * xm)


def curves(levels):
    models, report = {}, []
    for direction in RUNS:
        rows = [dict(r, base=(r['single_L'] + r['single_R']) / 2)
                for r in levels if r['direction'] == direction]
        for col in ('base', 'dual_L', 'dual_R'):
            for fold in FITS:
                train = [r for r in rows if fold == 'all' or r['duty_pm'] % 2 == int(fold == 'odd')]
                hold = [r for r in rows if r not in train]
                line = fit(train, col)
                models[direction, col, fold] = line
                deviations = [abs(line.rate(abs(r['duty_pm'])) - r[col]) for r in hold]
                report.append(dict(direction=direction, series=col, fit=fold, n=len(train),
                                   slope=line.slope, intercept=line.intercept,
                                   at60=line.rate(60), at79=line.rate(79), n_out=len(hold),
                                   mae_out=mean(deviations) if hold else '',
                                   max_abs_out=max(deviations) if hold else ''))
                require(line.rate(60) <= min(PROFILE) and max(PROFILE) <= line.rate(79),
                        f'{direction} {col} {fold}: target outside fitted interval')
    return models, report


def command(base, kp, reference, measured):
    """Signed CPS in, signed integer permille out, magnitude limited to model support."""
    require(all(isfinite(v) for v in (kp, reference, measured)) and kp >= 0,
            'invalid P input')
    if reference == 0:
        return 0, False
    sign = 1 if reference > 0 else -1
    require(sign * measured > 0, 'moving model cannot start or reverse')
    bias = base.inverse(abs(reference))
    require(DUTIES[0] <= bias <= DUTIES[-1], 'target outside supported feedforward range')
    raw = floor(bias + kp * (abs(reference) - sign * measured) + 0.5)
    clipped = min(DUTIES[-1], max(DUTIES[0], raw))
    return sign * clipped, raw != clipped


@dataclass
class Track:
    line: Line
    velocity: float
    measured: float
    queued: int
    position: float = 0.0

    def advance(self, setting, tau_ms, delay):
        """Exact first-order evolution with constant input, quantized interval encoder."""
        u = self.queued if delay else setting
        self.queued = setting
        tau = tau_ms / 1000
        change = 1 - exp(-DT / tau)
        equilibrium = self.line.rate(abs(u))
        offset = self.velocity - equilibrium
        ticks = equilibrium * DT + offset * tau * change
        self.velocity = equilibrium + offset * (1 - change)
        count = floor(self.position + ticks) - floor(self.position)
        self.position += ticks
        self.measured = count / DT if u > 0 else -count / DT
        return u


def simulate(models, direction, fold, tau_ms, delay, kp):
    sign = RUNS[direction][0]
    base = models[direction, 'base', 'all']
    start = sign * PROFILE[0]
    initial = command(base, 0, start, start)[0]
    tracks = [Track(models[direction, 'dual_' + side, fold], abs(start), start, initial)
              for side in 'LR']
    trace = []
    for step, value in enumerate(PROFILE):
        ref = sign * value
        for i in range(TICKS):
            row = dict(direction=direction, fit=fold, tau_ms=tau_ms, delay=delay, kp=kp,
                       step=step, end_ms=(step * TICKS + i + 1) * 100, target=ref)
            for side, track in zip('LR', tracks, strict=True):
                setting, clipped = command(base, kp, ref, track.measured)
                row[side + '_request'] = setting
                row[side + '_clipped'] = int(clipped)
                row[side + '_applied'] = track.advance(setting, tau_ms, delay)
                row[side] = track.measured
                row[side + '_error'] = ref - track.measured
            row['abs_gap'] = abs(row['L'] - row['R'])
            trace.append(row)
    return trace


def response(segment, prior, tolerance):
    """Times in ms relative to a reference change. Blank if criterion not met."""
    target = segment[0]['target']
    step_sign = 1 if target > prior else -1
    inside = [max(abs(x[s] - target) for s in 'LR') <= tolerance for x in segment]
    first = (inside.index(True) + 1) * 100 if any(inside) else ''
    # Count the entire final uninterrupted in-band sequence, not just initial entry.
    last_bad = max((i for i, ok in enumerate(inside) if not ok), default=-1)
    settled = (last_bad + 2) * 100 if len(segment) - last_bad - 1 >= 5 else ''
    peaks = [max(0, max(step_sign * (x[side] - target) for x in segment)) for side in 'LR']
    return first, settled, peaks


def score(trace):
    info = {k: trace[0][k] for k in ('direction', 'fit', 'tau_ms', 'delay', 'kp')}
    steps = []
    for idx in range(1, len(PROFILE)):
        part = trace[idx * TICKS:(idx + 1) * TICKS]
        old = trace[idx * TICKS - 1]['target']
        hit, settled, peaks = response(part, old, 10)
        hit20, settled20, _ = response(part, old, 20)
        steps.append(dict(**info, step=idx, prior=old, target=part[0]['target'],
                          first10_ms=hit, settle10_ms=settled, first20_ms=hit20,
                          settle20_ms=settled20, overshoot_L=peaks[0], overshoot_R=peaks[1],
                          final_L=mean(x['L'] for x in part[-10:]),
                          final_R=mean(x['R'] for x in part[-10:])))
    # Exclude only the common initial condition, before the first change.
    active = trace[TICKS:]
    mae = [mean(abs(x[s + '_error']) for x in active) for s in 'LR']
    travel = sum(abs(b[s + '_request'] - a[s + '_request'])
                 for a, b in zip(trace[TICKS - 1:], active) for s in 'LR')
    result = dict(**info, mae_L=mae[0], mae_R=mae[1], mae=mean(mae),
                  gap=mean(x['abs_gap'] for x in active),
                  peak=max(max(x['overshoot_L'], x['overshoot_R']) for x in steps),
                  hit10=sum(x['first10_ms'] != '' for x in steps),
                  settled10=sum(x['settle10_ms'] != '' for x in steps),
                  settled20=sum(x['settle20_ms'] != '' for x in steps),
                  travel_pm_per_s=travel / (2 * len(active) * DT),
                  clipped=sum(x[s + '_clipped'] for x in active for s in 'LR'))
    return result, steps


def sweep_summary(results):
    rows = []
    for direction, gain in product(RUNS, GAINS):
        selection = [r for r in results if r['direction'] == direction and r['kp'] == gain]
        baseline = [r for r in results if r['direction'] == direction and r['kp'] == 0]
        require(len(selection) == len(baseline) == len(FITS)*len(TAUS)*len(DELAYS), 'missing case')
        lower = 0
        screened = 0
        for curr, prev in zip(selection, baseline, strict=True):
            require(all(curr[k] == prev[k] for k in ('fit', 'tau_ms', 'delay')), 'case mismatch')
            improved = curr['mae'] < prev['mae'] and curr['gap'] < prev['gap']
            lower += improved
            screened += (improved and not curr['clipped'] and curr['peak'] <= prev['peak']
                                and curr['settled10'] >= prev['settled10'])
        rows.append(dict(direction=direction, kp=gain, scenarios=len(selection),
                         lower_both=lower, screened=screened,
                         mae_median=median(x['mae'] for x in selection),
                         mae_max=max(x['mae'] for x in selection),
                         gap_median=median(x['gap'] for x in selection),
                         gap_max=max(x['gap'] for x in selection),
                         peak_max=max(x['peak'] for x in selection),
                         settled10=sum(x['settled10'] for x in selection),
                         settled20=sum(x['settled20'] for x in selection),
                         clipped_cases=sum(x['clipped'] > 0 for x in selection),
                         max_travel=max(x['travel_pm_per_s'] for x in selection)))
    return rows


def replay_levels(models):
    """Predict real dual runs with alternate duties withheld. No virtual feedback here."""
    records = []
    for direction, (sign, run, _, _) in RUNS.items():
        measured = checked_points(run, sign, ('left', 'right'))
        for fold in ('even', 'odd'):
            tracks = [Track(models[direction, 'dual_' + s, fold],
                            abs(measured[0][side + '_cps']), measured[0][side + '_cps'],
                            sign * 79) for side, s in [('left', 'L'), ('right', 'R')]]
            for i, x in enumerate(measured):
                pm = x['left_pwm']
                for t in tracks:
                    t.advance(pm, 150, 0)
                # First plateau is warm-up. Score only levels not used in this fit.
                if i < 10 or abs(pm) % 2 == int(fold == 'odd'):
                    continue
                a, b = tracks
                records.append(dict(direction=direction, fit=fold, tel=x['tel_count'],
                                    duty_pm=pm, measured_L=x['left_cps'], measured_R=x['right_cps'],
                                    predicted_L=a.measured, predicted_R=b.measured))
    return sorted(records, key=lambda row: (row['direction'], row['tel']))


def analyze(dest):
    levels, actual = recover()
    models, lines = curves(levels)
    results, transients, selected, examples = [], [], [], []
    for d, fit_name, tau, delay, gain in product(RUNS, FITS, TAUS, DELAYS, GAINS):
        trace = simulate(models, d, fit_name, tau, delay, gain)
        result, steps = score(trace)
        results.append(result)
        transients.extend(steps)
        if (fit_name, tau, delay) == ('all', 150, 0):
            selected.append(result)
            examples.extend(trace)
    dest.mkdir(parents=True, exist_ok=True)
    for name, values in [('measured', actual), ('levels', levels), ('fits', lines),
                         ('replay', replay_levels(models)), ('nominal', selected),
                         ('traces', examples), ('steps', transients),
                         ('scenarios', results), ('sweep', sweep_summary(results))]:
        write(dest / (name + '.csv'), values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    analyze(parser.parse_args().out)
