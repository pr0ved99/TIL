"""Read a format-119 ground trial offline (119, 125, 130, 133, 145, 150, 159, 169 and 176 screens). Never sends commands."""
import argparse
import csv
import json
import re
from functools import lru_cache
from pathlib import Path

PIVOT_SCREENS = (145, 150, 159, 169, 176)
START_SCREENS = (169, 176)
TIMED_SCREENS = (133, *PIVOT_SCREENS)
SPEED_SCREENS = (130, *TIMED_SCREENS)
SUPPORTED_SCREENS = (119, 125, *SPEED_SCREENS)
FIELDS = ('ms', 'applied_ms', 'cps_L', 'cps_R', 'pm_L', 'pm_R')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def uint(x):
    return type(x) is int and 0 <= x < 2**32


def stream(items):
    require(type(items) is list and len(items) <= 512, 'record count')
    last = -1
    for t, x in items:
        require(type(t) is int and t >= last and isinstance(x, dict), 'receipt order')
        last = t
        yield x


@lru_cache(maxsize=1)
def profiles():
    """Read the same small table the firmware includes. No C execution."""
    source = Path(__file__).resolve().parents[3] / '03_Firmware/shared/ground_pi.def'
    speeds, times = {}, {}
    for line in source.read_text(encoding='utf-8').splitlines():
        line = line.partition('//')[0].strip()
        if not line:
            continue
        match = re.fullmatch(r'GROUND_(SPEED|TIME)\(([0-9]+(?:, *[0-9]+)+)\)', line)
        require(match, f'invalid ground profile: {line}')
        key, *args = map(int, match[2].split(','))
        if match[1] == 'SPEED':
            require(key not in speeds and 100 <= key <= 500 and len(args) == 1 and
                    0 < args[0] <= 100000, 'invalid ground speed')
            speeds[key] = args[0]
        else:
            require(key not in times and 1 <= key <= 5 and len(args) == 2 and
                    args[0] > 0 and args[0] + 500*args[1] <= 2600, 'invalid ground time')
            times[key] = tuple(args)
    require(speeds and times, 'empty ground profiles')
    return speeds, times


def directions(motion):
    require(motion in ('W', 'A', 'D'), 'unknown motion')
    return (-1 if motion == 'A' else 1, -1 if motion == 'D' else 1)


def launch_pair(log, ui, motion):
    """The signed pair must match the launch setting saved at selection time."""
    manual = ui == 176 and motion in ('A', 'D') and log.get('liftedTurn') is False
    if manual:
        require(log.get('powerAttempt') in ('unknown', 'first', 'repeat'), 'power attempt')
    else:
        require('powerAttempt' not in log, 'unexpected power attempt')
    if ui not in START_SCREENS:
        require('startPm' not in log, 'legacy start')
    if ui not in (159, *START_SCREENS):
        require('launch' not in log and 'liftedTurn' not in log, 'legacy launch')
        return None
    lifted = log.get('liftedTurn')
    require(type(lifted) is bool, 'launch selection')
    require(not lifted or (motion == 'A' and log['surface'] == 'air'), 'lifted A only')
    ls, rs = directions(motion)
    start = log.get('startPm') if ui in START_SCREENS else 90
    # The v176 file format preserves the driver envelope at the time of recording.
    require(uint(start) and 0 < start <= (200 if manual else 100) and
            (not lifted or start == 90) and (ui != 176 or manual or start == 90), 'launch level')
    expected = [ls * (95 if lifted else start), rs * start]
    require(log.get('launch') == expected and all(type(v) is int for v in log['launch']),
            'launch PWM')
    return expected


def settings(log):
    ui = log.get('ui', 119)
    require(uint(ui) and ui in SUPPORTED_SCREENS, 'screen')
    if ui in PIVOT_SCREENS:
        directions(log.get('motion'))
    else:
        require('motion' not in log, 'legacy motion')
    if ui in TIMED_SCREENS:
        speeds, times = profiles()
        goal, seconds, limit = (log.get(k) for k in ('goal', 'seconds', 'limit'))
        require(uint(goal) and goal in speeds, 'target speed')
        require(uint(seconds) and seconds in times, 'duration')
        fixed, scale = times[seconds]
        require(uint(limit) and 0 < limit <= fixed + scale*goal, 'count limit')
        if ui in PIVOT_SCREENS and log['motion'] != 'W':
            require((goal, seconds) == (400, 5), 'pivot settings')
        return ui, goal, seconds, limit
    # Preserve earlier capture contracts independently of today's firmware menu.
    require('seconds' not in log and 'limit' not in log, 'legacy duration')
    goal = log.get('goal') if ui == 130 else 500
    require(uint(goal) and goal in (400, 500) and (ui == 130 or 'goal' not in log), 'target speed')
    return ui, goal, 2, 1100


def recover(log):
    require(log['version'] == 119 and log['surface'] in ('air', 'marble', 'carpet'), 'profile')
    require(log['overflow'] is False, 'capture overflow')
    ui, goal, seconds, limit = settings(log)
    motion = log.get('motion', 'W')
    ls, rs = directions(motion)
    launch = launch_pair(log, ui, motion)
    start = log.get('startPm', 90)
    duration_ms = seconds * 1000
    max_rows = (duration_ms - 300) // 100
    identity = tuple(log[k] for k in ('boot', 'session', 'sel'))
    require(all(map(uint, identity)) and all(identity[1:]), 'session')
    tel = list(stream(log['telemetry']))
    for x in tel:
        require(x['source'] == 'STM_UART' and x['boot_id'] == identity[0], 'other telemetry')
    rows, pair, last = [], None, None
    launch_samples = {}
    terminal = ('PASS', 'ABORTED', 'UNCONFIRMED')
    for x in stream(log['states']):
        require(x['kind'] == 'pv_state' and (x['boot'], x['session']) == identity[:2], 'other tab')
        # A READY packet in flight can arrive between selection and its ACK.
        if last is None and x['phase'] == 'READY' and x['owner'] == x['sel'] == 0:
            continue
        require((x['owner'], x['sel']) == identity[1:] and x['target'] == 0 and
                x['ctl'] == 'PI_GROUND' and uint(x['goal']) and x['goal'] == goal, 'other run')
        if ui in PIVOT_SCREENS:
            require(x.get('motion') == motion, 'changed motion')
            if ui in START_SCREENS and x['index'] == 1:
                require(uint(x.get('level')) and x['level'] == start, 'changed launch level')
            if launch:
                require(x.get('launch') == launch and all(type(v) is int for v in x['launch']),
                        'changed launch')
            else:
                require('launch' not in x, 'legacy state launch')
            sample_ms = x.get('launchSampleMs')
            if 'launchSampleMs' in x:
                require(ui == 176 and 'powerAttempt' in log and uint(sample_ms) and sample_ms < 1000 and
                        x['index'] == 1 and x['fresh'] is True and x['updates'] in (0, 1) and
                        [x['left'], x['right']] == launch and
                        all(type(x[k]) is int for k in ('left','right','lc','rc')), 'launch sample')
                sample = [x['lc'], x['rc']]
                require(launch_samples.setdefault(sample_ms, sample) == sample, 'changed launch sample')
            if x.get('fresh') is True and x['phase'] == 'RUNNING':
                left_pm, right_pm = x['left'], x['right']
                if launch and not x['updates'] and (left_pm or right_pm):
                    require([left_pm, right_pm] == launch, 'applied launch')
                require(type(left_pm) is int and type(right_pm) is int and
                        ((left_pm == right_pm == 0) or
                         (ui == 176 and (not x['updates'] or sample_ms is not None) and [left_pm, right_pm] == launch) or
                         (0 < ls * left_pm <= 100 and 0 < rs * right_pm <= 100)), 'live PWM')
        else:
            require('motion' not in x, 'legacy state motion')
        if ui in TIMED_SCREENS:
            require(uint(x.get('seconds')) and x['seconds'] == seconds and
                    uint(x.get('limit')) and x['limit'] == limit, 'changed trial settings')
        else:
            require('seconds' not in x and 'limit' not in x, 'legacy trial settings')
        require(x['phase'] in ('RUNNING', 'STOPPING', 'CANCELLED', *terminal), 'phase')
        if last and last['phase'] in terminal:
            require(all(x[k] == last[k] for k in ('phase','updates','g','index','reason','sides')),
                    'changed terminal')
        n, g = x['updates'], x['g']
        require(uint(n) and len(rows) <= n <= max_rows and type(g) is list and
                len(g) == 2 + min(n, 2) and all(map(uint, g[:2])), 'invalid count')
        if n:
            require(g[0] and pair in (None, g[:2]), 'changed ARM or first tick')
            pair = g[:2]
        else:
            require(g == [0, 0], 'early row')
        for i, r in enumerate(g[2:], n-min(n, 2)):
            require(i <= len(rows) and type(r) is list and len(r) == 6 and
                    all(map(uint, r[:2])) and all(type(v) is int for v in r[2:]), 'missing row')
            if i < len(rows):
                require(rows[i] == r, 'conflicting row')
                continue
            ms, at, l, right, lp, rp = r
            require(300 <= ms <= at < duration_ms and at-ms <= 20 and
                    (not rows or 100 <= ms-rows[-1][0] <= 120), 'sample timing')
            require(0 < ls*l < 1000 and 0 < rs*right < 1000 and
                    0 < ls*lp <= 100 and 0 < rs*rp <= 100, 'speed or PWM')
            rows.append(r)
        caps = [x['capL'], x['capR']]
        require(all(map(uint, caps)) and
                caps == [sum(abs(r[i]) == 100 for r in rows) for i in (4,5)], 'cap counts')
        last = x
    result = log['result']
    require(type(result['verified']) is bool, 'verification')
    phase = 'UNCONFIRMED'
    if last and result['verified'] and last['phase'] == result['phase'] and last['phase'] in ('PASS','ABORTED'):
        phase = last['phase']
        require(last['fresh'] is True and all(type(last[k]) is int and last[k] == 0
                for k in ('left','right','lc','rc')), 'missing final zero')
        if phase == 'PASS':
            require(last['index'] == 2 and last['level'] == 0 and uint(last['proposed']) and last['proposed'] == start and
                    last['sides'] == 0 and not last['reason'] and rows and rows[-1][0] >= duration_ms-120,
                    'completion mismatch')
        else:
            require(last['reason'] and last['proposed'] == 0, 'abort reason')
    meta = dict(version=119, surface=log['surface'], boot=identity[0], session=identity[1],
                selection=identity[2], arm=pair[0] if pair else None, first_ms=pair[1] if pair else None,
                terminal=phase, reason=(last or {}).get('reason') or None, window_message=result.get('hint'),
                sides=(last or {}).get('sides'), telemetry_packets=len(tel), received_rows=len(rows),
                final_zero_confirmed=phase in ('PASS','ABORTED'), physical_stop='unmeasured')
    if ui in SPEED_SCREENS:
        meta.update(ui=ui, goal=goal)
    if ui in TIMED_SCREENS:
        meta.update(seconds=seconds, limit=limit)
    if ui in PIVOT_SCREENS:
        meta.update(motion=motion, goal_L=ls*goal, goal_R=rs*goal)
    if launch:
        meta.update(launch=launch, liftedTurn=log['liftedTurn'])
    if ui in START_SCREENS:
        meta['startPm'] = start
    if ui == 176 and 'powerAttempt' in log:
        require(not rows or not launch_samples or max(launch_samples) < rows[0][0], 'late launch sample')
        require(start <= 100 or not rows or rows[0][1] < 500, 'late PI handoff')
        meta.update(powerAttempt=log['powerAttempt'], piReported=bool(rows),
                    launchSamples=[dict(ms=t, cps=launch_samples[t]) for t in sorted(launch_samples)],
                    firstPIWindowMs=rows[0][0] if rows else None,
                    firstPIAppliedMs=rows[0][1] if rows else None,
                    firstPICps=rows[0][2:4] if rows else None)
    return meta, rows


def metrics(rows, goal=500, motion='W'):
    ls, rs = directions(motion)
    require(uint(goal) and (goal in (400, 500) or goal in profiles()[0]), 'target speed')
    require(all(ls*r[2] > 0 and rs*r[3] > 0 for r in rows), 'metrics motion mismatch')
    # Row i measures (t[i-1], t[i]]. PWM i takes effect after that window.
    windows = [(b[0]-a[0], b[2], b[3]) for a, b in zip(rows, rows[1:])]
    duration = sum(dt for dt, _, _ in windows)

    def mean(fn):
        return round(sum(dt*fn(l, r) for dt, l, r in windows)/duration, 3) if duration else None

    caps = [sum(abs(row[i]) == 100 for row in rows) for i in (4,5)]
    return dict(window_ms=duration, mean_cps=[mean(lambda l,r:l), mean(lambda l,r:r)],
                mae_cps=[mean(lambda l,r:abs(l-ls*goal)), mean(lambda l,r:abs(r-rs*goal))],
                mean_abs_gap_cps=mean(lambda l,r:abs(ls*l-rs*r)), cap_reports=caps,
                cap_pct=[round(100*n/len(rows), 3) if rows else None for n in caps])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--csv', type=Path, help='create a new file with the recovered rows')
    args = parser.parse_args()
    try:
        meta, rows = recover(json.loads(args.capture.read_text(encoding='utf-8')))
        if args.csv:
            with args.csv.open('x', newline='', encoding='utf-8') as f:
                out = csv.writer(f)
                keys = ('version','surface','boot','session','selection','arm','first_ms','terminal')
                if 'goal' in meta:
                    keys += ('ui', 'goal')
                if 'seconds' in meta:
                    keys += ('seconds', 'limit')
                if 'motion' in meta:
                    keys += ('motion', 'goal_L', 'goal_R')
                if 'startPm' in meta:
                    keys += ('startPm', 'liftedTurn')
                if 'powerAttempt' in meta:
                    keys += ('powerAttempt', 'firstPIAppliedMs')
                out.writerow([*keys,'n',*FIELDS])
                for n,row in enumerate(rows,1):
                    out.writerow([*(meta[k] for k in keys),n,*row])
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.error(f'invalid or inaccessible capture/output: {error}')
    summary = metrics(rows, meta.get('goal', 500), meta.get('motion', 'W')) if meta['terminal'] == 'PASS' else None
    print(json.dumps(dict(**meta, completed_metrics=summary), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
