"""SENSOR-LINK-112. Compare requested setpoints, never PWM or predicted wheel speeds."""
import argparse
from bisect import bisect_right
from collections import Counter
from itertools import pairwise
import json
from pathlib import Path
from statistics import median

from replay_forward import LOG, PERIOD, SOURCE, events, phases, project, read, write

PREVIOUS = LOG / '2026-12-18_sensor_link_103'
STEP = 15
SIDES = 'LR'


def route():
    trial = events(SOURCE / 'arrive')
    rows = project('arrive', trial)
    saved = [r for r in read(PREVIOUS / 'targets.csv') if r['case'] == 'arrive']
    assert [{k: str(v) for k, v in r.items()} for r in rows] == saved
    assert trial.frames[-1].kind == 'DISARM' and rows[-1]['until'] == trial.frames[-1].at
    assert all(r['until'] == s['ms'] and r['duration'] > 0 for r, s in pairwise(rows))
    return rows


def advance(old, requested, step=STEP):
    # A hypothetical symmetric slew limit on a *moving* reference only.
    return old + max(-step, min(step, requested-old))


def select(rows, offset, period=PERIOD):
    """Latest dispatched pair at each tick. Truncate the last hold at DISARM."""
    if not 0 <= offset < period:
        raise ValueError('offset outside one period')
    times = [r['ms'] for r in rows]
    stop = rows[-1]['until']
    limited = None
    result = []
    for t in range(times[0]+offset, stop, period):
        r = rows[bisect_right(times, t)-1]
        goals = [r['goal_'+s] for s in SIDES]
        assert min(goals) > 0  # This trace contains forward movement only.
        limited = goals if limited is None else [advance(a, b) for a, b in zip(limited, goals)]
        tick = dict(phase_ms=offset, ms=t, until=min(t+period, stop), number=r['number'],
                    since_dispatch_ms=t-r['ms'], since_source_ms=t-r['stamp'])
        for side, goal, candidate in zip(SIDES, goals, limited):
            tick['latest_'+side] = goal
            tick['step15_'+side] = candidate
        result.append(tick)
    return result


def compare(rows, ticks, begin, end):
    """Exact overlap of two piecewise constant signals, half-open millisecond intervals."""
    totals = Counter()
    i = 0
    for tick in ticks:
        lo, hi = max(begin, tick['ms']), min(end, tick['until'])
        if lo >= hi:
            continue
        while rows[i]['until'] <= lo:
            i += 1
        while lo < hi:
            ref = rows[i]
            dt = min(hi, ref['until']) - lo
            assert ref['ms'] <= lo and dt > 0
            totals['ms'] += dt
            for mode in ('latest', 'step15'):
                errors = [tick[mode+'_'+s]-ref['goal_'+s] for s in SIDES]
                for side, diff in zip(SIDES, errors):
                    totals[mode+'_mae_'+side] += abs(diff)*dt
                totals[mode+'_mae_gap'] += abs(errors[0]-errors[1])*dt
                totals[mode+'_net_R'] += errors[1]*dt
            lo += dt
            if lo == ref['until']:
                i += 1
    assert totals['ms'] == end-begin
    return {k: round(v / (1000 if '_net_' in k else totals['ms']), 4)
            for k, v in totals.items() if k != 'ms'}


def analyze(rows, out):
    stop = rows[-1]['until']
    start = rows[145]['ms']  # #146, last stretch with L=500
    assert rows[144]['goal_L'] != 500 and all(r['goal_L'] == 500 for r in rows[145:])
    all_ticks, stats = [], []
    hits = Counter()
    for expected in phases(rows):
        offset = expected['phase_ms']
        ticks = select(rows, offset)
        ids = {t['number'] for t in ticks}
        assert len(ticks) == expected['ticks'] and len(ids) == expected['unique']
        assert (169 in ids) == expected['applied_169']
        assert min(t['latest_R'] for t in ticks) == expected['min_R']
        assert sum(rows[n-1]['below280'] for n in ids) == expected['low_ticks']
        hits.update(ids)
        tail = [t for t in ticks if t['ms'] >= start]
        pairs = [(a, b) for a, b in pairwise(ticks) if b['ms'] >= start]
        assert pairs[0][0]['step15_R'] == pairs[0][0]['latest_R'] == 500
        rec = dict(phase_ms=offset, ticks=len(ticks), skipped_ids=len(rows)-len(ids),
                   selected_169=int(169 in ids), low_ticks=expected['low_ticks'],
                   min_latest_R=min(t['latest_R'] for t in tail),
                   min_step15_R=min(t['step15_R'] for t in tail),
                   step15_R_at_169=next((t['step15_R'] for t in tail if t['number']==169), ''),
                   last_id=ticks[-1]['number'], final_hold_ms=stop-ticks[-1]['ms'])
        for side in SIDES:
            deltas = [b['latest_'+side]-a['latest_'+side] for a, b in pairs]
            rec['min_change_'+side], rec['max_change_'+side] = min(deltas), max(deltas)
        # #146 changes the faster side for the rest of the recorded movement.
        # A positive L-R is a rightward turn request, not a measured yaw.
        for mode in ('latest', 'step15'):
            def gap(t):
                return t[mode+'_L'] - t[mode+'_R']
            turn = next(t['ms'] for t in tail if gap(t) > 0)
            assert all(gap(t) < 0 if t['ms'] < turn else gap(t) > 0
                       for t in ticks if t['until'] > start)
            rec[mode+'_turn_ms'] = turn
            rec[mode+'_lag_ms'] = turn-start
        rec['extra_ms'] = rec['step15_lag_ms']-rec['latest_lag_ms']
        rec.update(compare(rows, ticks, start, stop))
        stats.append(rec)
        all_ticks.extend(ticks)

    # Every issued move lasts < 100 ms, so it can be selected at most once per phase.
    assert all(hits[r['number']] == r['duration'] for r in rows)
    out.mkdir(parents=True, exist_ok=True)
    write(out / 'commands.csv', [dict(r, selected_offsets=hits[r['number']]) for r in rows])
    write(out / 'ticks.csv', all_ticks)
    write(out / 'phases.csv', stats)
    source = json.loads((SOURCE / 'arrive/source.json').read_text())
    summary = dict(source_samples_including_zero=len(source),
                   source_interval_median_ms=median(b[2]-a[2] for a, b in pairwise(source)),
                   moving_commands=len(rows), period_ms=PERIOD, tested_offsets=len(stats),
                   start_ms=start, stop_ms=stop, low_ms=sum(r['duration'] for r in rows if r['below280']),
                   stop_rule='DISARM at stop_ms, excluded from every movement window')
    summary['histograms'] = {k: dict(Counter(r[k] for r in stats)) for k in (
        'ticks', 'skipped_ids', 'low_ticks', 'min_latest_R', 'min_step15_R', 'step15_R_at_169', 'extra_ms')}
    summary['ranges'] = {k: [min(r[k] for r in stats), max(r[k] for r in stats)]
                         for k in stats[0] if 'lag_ms' in k or 'change_' in k or '_mae_' in k or '_net_' in k}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    return summary


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O for input verification')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    print(json.dumps(analyze(route(), parser.parse_args().output), indent=2))
