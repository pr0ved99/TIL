"""Compare native Linux C against the frozen SENSOR-LINK 66 Python reference."""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from math import floor
from pathlib import Path
from statistics import mean, median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CORE = HERE.parents[1] / 'stm32_uart_mvp/Core'
sys.path.insert(0, str(HERE.parent / 'duty_bench_candidate'))
import speed_p66 as ref

OUT = ref.BASE / '2026-12-17_sensor_link_67'
CC = ['gcc', '-std=c11', '-pedantic', '-Wall', '-Wextra', '-Wshadow', '-Wconversion',
      '-Werror', '-O2', '-fsanitize=undefined', '-fno-sanitize-recover=all', '-I', str(CORE / 'Inc')]


def build(tmp, fixture):
    binary = Path(tmp) / fixture
    extra = [CORE / 'Src/encoder_speed.c'] if fixture == 'alignment' else []
    subprocess.run([*CC, *extra, HERE / 'speed_p67.c', HERE / (fixture + '.c'), '-o', binary], check=True)
    return binary


def reference(models):
    """No changes to 66. Confirm its replay still equals its saved scorecard."""
    scorecard = ref.read(ref.OUT / 'scenarios.csv')
    tasks = list(product(ref.RUNS, ref.FITS, ref.TAUS, ref.DELAYS, ref.GAINS))
    for task, saved in zip(tasks, scorecard, strict=True):
        trace = ref.simulate(models, *task)
        scores, _ = ref.score(trace)
        assert {key: str(value) for key, value in scores.items()} == saved
        yield task, trace, not scores['clipped']


def vectors(cases, models):
    for (d, _, _, _, gain), trace, full in cases:
        target = trace[0]['target']
        prior = ref.command(models[d, 'base', 'all'], 0, target, target)[0]
        left = right = target
        prev_l = prev_r = prior
        for i, row in enumerate(trace):
            yield (int(i == 0), int(full), round(gain * 1000), row['target'],
                   int(left), int(right), prev_l, prev_r)
            left, right = row['L'], row['R']
            prev_l, prev_r = row['L_request'], row['R_request']


def echo_model(cases, models, replies):
    """Check raw integer outputs first. Then feed only the model bounded pair into 66."""
    summary, examples, caps = [], [], []
    for (d, fit, tau, delay, gain), trace, full in cases:
        sign = ref.RUNS[d][0]
        start = trace[0]['target']
        base = models[d, 'base', 'all']
        prior = ref.command(base, 0, start, start)[0]
        motors = [ref.Track(models[d, 'dual_' + s, fit], abs(start), start, prior) for s in 'LR']
        totals = Counter()
        for row in trace:
            pair = tuple(map(int, next(replies).split()))
            for side, motor, pm in zip('LR', motors, pair, strict=True):
                target = row['target']
                expected = sign * floor(base.inverse(abs(target)) +
                                        gain * sign * (target - motor.measured) + 0.5)
                assert sign * expected > 0
                capped = sign * min(100, abs(expected))
                assert capped == pm, (d, fit, tau, delay, gain, row['end_ms'], side, capped, pm)
                # The old virtual plant was fitted on 60..79. Never feed this
                # lower bound back into the control function or use on a robot.
                limited = sign * min(79, max(60, abs(pm)))
                if expected != pm:
                    caps.append(dict(direction=d, fit=fit, tau_ms=tau, delay_ticks=delay,
                                     kp=gain, end_ms=row['end_ms'], side=side, target=target,
                                     prev_cps=int(motor.measured), formula=expected,
                                     c_request=pm, p66_request=limited))
                totals['low'] += abs(pm) < 60
                totals['high'] += abs(pm) > 79
                assert limited == row[side + '_request']
                assert (limited != pm) == bool(row[side + '_clipped'])
                previous = int(motor.measured)
                assert motor.advance(limited, tau, delay) == row[side + '_applied']
                assert motor.measured == row[side]
                if (fit, tau, delay, gain) == ('all', 150, 0, 0.1):
                    examples.append(dict(direction=d, end_ms=row['end_ms'], side=side,
                                         target=target, prev_cps=previous, error=target-previous,
                                         base_pm=base.inverse(abs(target)), c_request=pm,
                                         p66_request=row[side + '_request'], sim_cps=int(motor.measured)))
        assert full == (not sum(totals.values()))
        summary.append(dict(direction=d, fit=fit, tau_ms=tau, delay_ticks=delay, kp=gain,
                            ticks=len(trace), c_guard_ticks=len(trace) if full else 0,
                            sim_low=totals['low'], sim_high=totals['high']))
    assert next(replies, None) is None
    return summary, examples, caps


def sensitivity(binary, models):
    """A counterfactual with a fixed reference. No inference of 5 ms snapshots."""
    details, totals = [], []
    for d, (sign, run, _, _) in ref.RUNS.items():
        obs = ref.checked_points(run, sign, ('left', 'right'))
        intervals = []
        for a, b in zip(obs, obs[1:]):
            dt = b['encoder_t_ms'] - a['encoder_t_ms']
            delta = [int(b[s+'_count']) - int(a[s+'_count']) for s in ('left', 'right')]
            derived = [sign * (abs(v) * 1000 // dt) for v in delta]
            intervals.append((b['tel_count'], dt, [b['left_cps'], b['right_cps']], derived))
        for k in (75, 100):
            ref_cps = 300 * sign
            data = ''.join(f'0 0 {k} {ref_cps} {l} {r} 0 0\n'
                           for _, _, measured, derived in intervals for l, r in (measured, derived))
            answers = iter(subprocess.check_output([binary], input=data, text=True).splitlines())
            records = []
            for tel, dt, measured, derived in intervals:
                via_cps, via_count = [list(map(int, next(answers).split())) for _ in range(2)]
                for i, side in enumerate('LR'):
                    for value, pm in ((measured[i], via_cps[i]), (derived[i], via_count[i])):
                        base = models[d, 'base', 'all'].inverse(300)
                        expected = floor(base + k * (300 - sign * value) / 1000 + 0.5)
                        assert 0 < expected <= 100 and pm == sign * expected
                    records.append(dict(run=run, tel=tel, side=side, dt_ms=dt, target=ref_cps,
                                        kp=k/1000, reported=measured[i], derived=derived[i],
                                        abs_cps=abs(measured[i] - derived[i]), via_report=via_cps[i],
                                        via_count=via_count[i], abs_pm=abs(via_cps[i] - via_count[i])))
            assert next(answers, None) is None and len(records) == 398
            details.extend(records)
            diff = [r['abs_cps'] for r in records]
            duty = [r['abs_pm'] for r in records]
            totals.append(dict(direction=d, kp=k/1000, n=len(diff), mean_abs_cps=mean(diff),
                               median_abs_cps=median(diff), max_abs_cps=max(diff),
                               changed=sum(x > 0 for x in duty), mean_abs_pm=mean(duty),
                               max_abs_pm=max(duty)))
    return details, totals


def check(out):
    models, _ = ref.curves(ref.recover()[0])
    cases = list(reference(models))
    data = ''.join(' '.join(map(str, v)) + '\n' for v in vectors(cases, models))
    with TemporaryDirectory() as tmp:
        print(subprocess.check_output([build(tmp, 'host')], text=True).strip())
        timing = subprocess.check_output([build(tmp, 'alignment')], text=True)
        assert len(timing.splitlines()) == 41
        print('PASS 40 synthetic offsets with STM encoder functions; +50 ms gives 300 vs 240 CPS')
        binary = build(tmp, 'replay')
        replay = subprocess.run([binary], input=data, stdout=subprocess.PIPE,
                                text=True, check=True)
        summary, examples, caps = echo_model(cases, models, iter(replay.stdout.splitlines()))
        details, totals = sensitivity(binary, models)
    checks = sum(r['ticks'] for r in summary)
    full = sum(r['c_guard_ticks'] > 0 for r in summary)
    guard = sum(r['c_guard_ticks'] for r in summary)
    print(f'PASS {len(cases)} prior scorecards, {checks} C pairs, {2*checks} signed requests checked at 100 pm cap')
    print(f'PASS {2*checks-len(caps)} exact pre-cap matches, {len(caps)} expected cap events')
    print(f'PASS {full} complete guarded cases, {guard} control updates, {guard*20} polls at 5 ms')
    print(f'PASS {len(cases)-full} math-only cases requiring external simulation limits')
    low, high = (sum(r['sim_' + key] for r in summary) for key in ('low', 'high'))
    print(f'PASS simulation-only clipping below 60: {low}, above 79: {high}; all simulated speeds match')
    assert (len(cases), checks, full, guard) == (288, 34560, 204, 24480)
    assert all(r['c_guard_ticks'] for r in summary if r['kp'] in (0.075, 0.1))
    assert len(caps) == 11 and (low, high) == (1054, 633)
    print('PASS 796 side observations compared for each of two hypothetical gains')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'alignment.csv').write_text(timing, encoding='utf-8')
    ref.write(out / 'cases.csv', summary)
    ref.write(out / 'nominal_c.csv', examples)
    ref.write(out / 'cap_events.csv', caps)
    ref.write(out / 'observer_inputs.csv', details)
    ref.write(out / 'observer_effect.csv', totals)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable checks.')
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    check(parser.parse_args().out)
