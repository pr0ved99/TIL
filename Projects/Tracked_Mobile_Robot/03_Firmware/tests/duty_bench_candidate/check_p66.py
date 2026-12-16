"""Offline verification of the SENSOR-LINK 66 reference, controller and scorecard."""
from itertools import product
from math import exp, isclose
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from unittest.mock import patch

import speed_p66 as p


def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('input should have been rejected')


def fixtures():
    # A known 300 CPS target at a base duty of 70 permille.
    base = p.Line(10, -400)
    for sign in (1, -1):
        for rate, pm in ((280, 72), (300, 70), (320, 68)):
            assert p.command(base, 0.1, 300*sign, rate*sign) == (pm*sign, False)
        assert p.command(base, 0.3, 300*sign, 150*sign) == (79*sign, True)
        assert p.command(base, 0.3, 300*sign, 500*sign) == (60*sign, True)
        assert p.command(base, 0, 300*sign, 200*sign) == (70*sign, False)
        assert p.command(base, 0.3, 0, sign*300) == (0, False)
    for args in ((-1, 300, 300), (1, 300, 0), (1, 300, -1), (1, 500, 400),
                 (1, 300, float('nan')), (float('inf'), 300, 200)):
        rejects(p.command, base, *args)
    # A one-tick delay acts on the input, before the plant response.
    plant = p.Track(base, 300, 300, 70)
    assert plant.advance(74, 150, 1) == 70 and plant.velocity == plant.measured == 300
    assert plant.advance(74, 150, 1) == 74
    assert isclose(plant.velocity, 340 - 40 * exp(-0.1 / 0.15))
    for _ in range(18):
        plant.advance(74, 150, 1)
    assert isclose(plant.position, 30 + 340 * 1.9 - 40 * 0.15 * (1 - exp(-1.9 / 0.15)))
    # First entry, later exit, sustained re-entry. Require at least five final reports.
    for sign in (1, -1):
        part = [dict(target=sign*300, L=sign*x, R=sign*300)
                for x in (280, 300, 330, 290, 300, 310, 300, 300)]
        assert p.response(part, sign*270, 10) == (200, 400, [30, 0])
        assert p.response(part[:-1], sign*270, 10) == (200, '', [30, 0])
        assert p.response(part, sign*340, 10) == (200, 400, [20, 0])
        assert p.response(part[:1]*8, sign*270, 10) == ('', '', [0, 0])
    print('PASS signed corrections, no correction, limits, invalid inputs, lag, integrated count, step metrics')


def replay():
    raw = list(p.samples([p.source('52/live2')]))
    i = next(i for i, (_, x) in enumerate(raw) if x['left_pwm'] == 70)
    for broken in (raw[:i] + raw[i+1:],
                   raw[:i] + [(raw[i][0], dict(raw[i][1], encoder_valid=False))] + raw[i+1:]):
        with patch.object(p, 'samples', return_value=broken):
            rejects(p.checked_points, '52/live2', 1, ('left', 'right'))
    levels, measured = p.recover()
    assert len(levels) == 40
    assert [(r['n'], r['mean_gap_abs']) for r in measured] == [(200, 38.75), (200, 51.8)]
    models, _ = p.curves(levels)
    validation = p.replay_levels(models)
    for d, expected in zip(p.RUNS, [(4140, 4080), (3740, 3970)], strict=True):
        rows = [r for r in validation if r['direction'] == d]
        assert len(rows) == len(set(r['tel'] for r in rows)) == 190
        assert all(r['duty_pm'] % 2 != int(r['fit'] == 'odd') for r in rows)
        for s, error in zip('LR', expected, strict=True):
            assert sum(abs(r['measured_'+s] - r['predicted_'+s]) for r in rows) == error
    print('PASS 6 source hashes, 80 speed pairs, 400 simultaneous reports, gaps rejected')
    print('PASS withheld levels, 380 unique reports, 100 ms MAE L/R = F 21.79/21.47, B 19.68/20.89 CPS')
    return models


def all_cases(models):
    cases = []
    for d, fit, tau, delay, gain in product(p.RUNS, p.FITS, p.TAUS, p.DELAYS, p.GAINS):
        rows = p.simulate(models, d, fit, tau, delay, gain)
        assert len(rows) == 120 and [r['end_ms'] for r in rows] == list(range(100, 12001, 100))
        for s in 'LR':
            prev = rows[0]['target']
            cmd = rows[0][s+'_request']
            for row in rows:
                target = row['target']
                sign = 1 if target > 0 else -1
                u = row[s+'_request']
                expected = models[d, 'base', 'all'].inverse(abs(target)) + gain * sign * (target - prev)
                assert u == sign * min(79, max(60, int(expected + 0.5)))
                assert row[s+'_applied'] == (cmd if delay else u)
                assert row[s] % 10 == 0 and sign * row[s] > 0
                cmd, prev = u, row[s]
        score, steps = p.score(rows)
        assert len(steps) == 3
        expected = sum(abs(x[s] - x['target']) for s in 'LR' for x in rows[30:]) / 180
        assert isclose(expected, score['mae'])
        assert score['gap'] == mean(abs(x['L'] - x['R']) for x in rows[30:])
        assert score['settled10'] <= score['hit10'] and score['settled10'] <= score['settled20']
        cases.append(score)
    assert len(cases) == 288
    table = p.sweep_summary(cases)
    assert [sum(r['screened'] for r in table if r['kp'] == k)
            for k in (0.075, 0.1)] == [36, 32]
    assert sum(r['lower_both'] for r in table if r['kp'] == 0.1) == 36
    print('PASS 288 simulations, 34560 paired ticks, 864 transitions, causal signed feedback and metrics')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    fixtures()
    all_cases(replay())
    with TemporaryDirectory() as tmp:
        p.analyze(Path(tmp))
        files = list(Path(tmp).glob('*.csv'))
        assert len(files) == 9
        for path in files:
            assert path.read_bytes() == (p.OUT / path.name).read_bytes(), path.name
    print('PASS 9 CSV files reproduced exactly from saved data')
