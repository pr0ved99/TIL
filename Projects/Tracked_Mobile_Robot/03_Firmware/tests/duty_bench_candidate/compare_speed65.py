"""SENSOR-LINK 65. Compare lifted-track speed at matched duties offline."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
from statistics import median

from levels import samples
from track_levels import summarize

BASE = Path(__file__).resolve().parents[3] / 'assets/logs/sensor_design'
PREFIX = '2026-12-16_sensor_link_'
OUT = BASE / (PREFIX + '65')

# label, actual drive mode, left and right recordings. Identical paths = simultaneous.
PAIRS = [
    ('54F', 'DOWN', '54/board/bench04', '54/board/bench05'),
    ('54FR', 'RDOWN', '54/board/bench06', '54/board/bench07'),
    ('54B', 'DOWN', '54/board/bench08', '54/board/bench10'),
    ('54BR', 'RDOWN', '54/board/bench09', '54/board/bench11'),
    ('53F', 'DOWN', '53/run13', '53/run14'),
    ('53FR', 'RDOWN', '53/run06', '53/run08'),
    ('53B', 'DOWN', '53/run02', '53/run03'),
    ('53BR', 'RDOWN', '53/run04b', '53/run05b'),
    ('bothF', 'DOWN', '52/live2', '52/live2'),
    ('bothB', 'DOWN', '53/run01', '53/run01'),
    ('bothFR1', 'RESTART', '52/live3', '52/live3'),
    ('bothFR2', 'RESTART', '52/live10', '52/live10'),
]
SOLO = [('55/left_forward/left', 'DOWN'), ('53/run16', 'RDOWN'),
        ('59/left_forward/observer', 'DOWN'), ('64/observer', 'DOWN')]
MAIN = [label for label,*_ in PAIRS[:4]]


def write(path, rows):
    with path.open('w', newline='', encoding='utf8') as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def source(name):
    return BASE / (PREFIX + name + '.jsonl.gz')


def windows(name, mode, audit):
    path = source(name)
    raw = list(samples([path]))
    where = {stamp: i for i,(stamp,_) in enumerate(raw)}
    steps = list(summarize(path, mode))
    kept = {}
    for step in steps:
        if not step['valid_full_step'] or (mode != 'DOWN' and not step['from_rest']):
            continue
        i = where[step['start']]
        points = [x for _,x in raw[i:i+10]]
        duty = step['duty_pm']
        direction = 1 if duty > 0 else -1
        assert len(points) == 10 and i > 0 and points[0]['encoder_arm_seq'] == step['arm']
        assert len({(x['boot_id'], x['encoder_arm_seq'], x['drop'], x['err']) for x in points}) == 1
        assert all(x['state']=='ARMED' and x['encoder_valid'] and x['encoder_arm_valid']
                   and x['stm_connected'] and not x['stm_stale'] for x in points)
        assert all(b['stm_t_ms']-a['stm_t_ms']==100 and b['tel_count']==a['tel_count']+1
                   for a,b in zip(points,points[1:]))
        a,b = points[4],points[-1]
        elapsed = b['encoder_t_ms'] - a['encoder_t_ms']
        assert 495 <= elapsed <= 505
        previous = raw[i-1][1]
        assert previous['stm_t_ms']+100 == points[0]['stm_t_ms']
        assert previous['encoder_arm_seq'] == points[0]['encoder_arm_seq']
        if step['from_rest']:
            assert i >= 2
            first_zero = raw[i-2][1]
            assert first_zero['stm_t_ms'] + 100 == previous['stm_t_ms']
            assert first_zero['boot_id'] == previous['boot_id']
            assert first_zero['encoder_arm_seq'] == previous['encoder_arm_seq']
        for side in ('left','right'):
            if step['track'] not in (side, 'both'):
                assert all(x[side+'_pwm']==x[side+'_cps']==0 for x in points)
                continue
            assert all(x[side+'_pwm']==duty for x in points)
            if step['from_rest']:
                assert all(x[side+'_pwm']==x[side+'_cps']==0 for _,x in raw[i-2:i])
            else:
                assert mode=='DOWN' and previous[side+'_pwm']==duty+direction
            c5,c10 = [int(x[side+'_count']) for x in (a,b)]
            delta = direction*(c10-c5)
            assert delta > 0 and (side,duty) not in kept
            kept[side,duty] = dict(run=name, mode=mode, side=side, duty_pm=duty,
                rest=int(step['from_rest']), first_tel=points[0]['tel_count'],
                last_tel=b['tel_count'], enc5_ms=a['encoder_t_ms'], enc10_ms=b['encoder_t_ms'],
                count5=c5, count10=c10, delta=delta, dt_ms=elapsed,
                rate=delta*1000/elapsed, tail=step[side+'_tail_cps'])
    audit.append(dict(run=name,mode=mode,raw_steps=len(steps),
        full_steps=len({pm for _,pm in kept}),excluded=len(steps)-len({pm for _,pm in kept}),
        sha256=sha256(path.read_bytes()).hexdigest()))
    return kept


def pair(label, mode, left, right, data):
    a = {d:w for (side,d),w in data[left].items() if side=='left'}
    b = {d:w for (side,d),w in data[right].items() if side=='right'}
    matches = {}
    for duty in sorted(a.keys() & b.keys(), key=abs):
        l,r = a[duty],b[duty]
        assert l['rest']==r['rest'] and (duty<0)==('B' in label)
        if left==right:
            assert l['first_tel']==r['first_tel'] and l['dt_ms']==r['dt_ms']
        matches[abs(duty)] = dict(group=label, mode=mode, simultaneous=int(left==right),
            left=left,right=right,duty_pm=duty,rest=l['rest'],L=l['rate'],R=r['rate'],
            R_minus_L=r['rate']-l['rate'],relative_pct=100*(r['rate']/l['rate']-1),
            tail_L=l['tail'],tail_R=r['tail'],tail_difference=r['tail']-l['tail'])
    return matches


def stats(label, rows):
    delta = [r['R_minus_L'] for r in rows]
    duties = [abs(r['duty_pm']) for r in rows]
    assert len(set(duties))==len(rows)==max(duties)-min(duties)+1
    return dict(group=label,lo_pm=min(duties),hi_pm=max(duties),n=len(rows),
        left_faster=sum(x<0 for x in delta),tie=delta.count(0),right_faster=sum(x>0 for x in delta),
        median_R_minus_L=median(delta),median_abs_gap=median(map(abs,delta)),
        median_relative_pct=median(r['relative_pct'] for r in rows),
        median_tail_difference=median(r['tail_difference'] for r in rows))


def matched(pairs, labels, duties, rest):
    result=[]
    for k in labels:
        rows = [pairs[k][d] for d in duties]
        assert all(r['rest']==rest for r in rows)
        result.append(stats(k,rows))
    return result


def cumulative(name, matched_rows, lo, hi):
    """Use adjacent raw reports across duty changes, including early transients."""
    first = matched_rows[hi]['duty_pm']
    sign = 1 if first > 0 else -1
    values = [x for _, x in samples([source(name)]) if lo <= abs(x['left_pwm']) <= hi]
    expected = [sign * pm for pm in range(hi, lo - 1, -1) for _ in range(10)]
    assert all(matched_rows[d]['simultaneous'] and not matched_rows[d]['rest']
               and matched_rows[d]['left'] == name for d in range(lo, hi + 1))
    assert all([x[k] for x in values] == expected for k in ('left_pwm', 'right_pwm'))
    assert all(x['state'] == 'ARMED' and x['encoder_valid'] and x['encoder_arm_valid']
               for x in values)
    assert len({(x['boot_id'], x['encoder_arm_seq'], x['drop'], x['err']) for x in values}) == 1
    assert all(b['stm_t_ms'] - a['stm_t_ms'] == 100 and b['tel_count'] == a['tel_count'] + 1
               for a, b in zip(values, values[1:]))
    start, end = values[0], values[-1]
    left, right = (sign * (int(end[k]) - int(start[k])) for k in ('left_count', 'right_count'))
    assert min(left, right) > 0
    return dict(run=name, start_pm=first, end_pm=lo * sign, reports=len(values),
                first_tel=start['tel_count'], last_tel=end['tel_count'],
                dt_ms=end['encoder_t_ms'] - start['encoder_t_ms'],
                L_start=start['left_count'], L_end=end['left_count'],
                R_start=start['right_count'], R_end=end['right_count'],
                L_delta=left, R_delta=right, R_minus_L=right - left,
                relative_pct=100 * (right - left) / left)


def analyze(dest):
    audit=[]
    data={}
    pairs={}
    for label,mode,left,right in PAIRS:
        for run in dict.fromkeys([left,right]):
            data[run] = windows(run,mode,audit)
        pairs[label] = pair(label,mode,left,right,data)
    for run,mode in SOLO:
        data[run] = windows(run,mode,audit)
    assert len(data) == len(audit) == 24
    # All four tests at the same duty, excluding the first (stationary) 10% step.
    common=set.intersection(*(set(pairs[k]) for k in MAIN))-{100}
    assert common==set(range(61,100))
    table=[]
    for k in MAIN:
        for lo,hi in [(61,99),(61,69),(70,79),(80,89),(90,99)]:
            table.extend(matched(pairs,[k],range(lo,hi+1),k.endswith('R')))
    # Prior 53 summary compared simultaneous drives over 60..75 permille.
    continuous = ('54F', '54B', 'bothF', 'bothB')
    table.extend(matched(pairs, continuous, range(60, 76), False))
    # Also retain every overlapping continuous duty to check range sensitivity.
    for groups in (continuous, ('54F', 'bothF')):
        running = [{d for d, r in pairs[k].items() if not r['rest']} for k in groups]
        table.extend(matched(pairs, groups, sorted(set.intersection(*running)), False))
    for k in ('54F','54FR','54B','54BR'):
        older='53'+k[2:]
        overlap=sorted(d for d in pairs[k].keys() & pairs[older].keys()
                       if pairs[k][d]['rest']==pairs[older][d]['rest'])
        table.extend(matched(pairs,[older,k],overlap,k.endswith('R')))
    changes=[]
    for first,second in [('54F','54B'),('54FR','54BR'),('54FR','54F'),('54BR','54B')]:
        for side in ('L','R'):
            diff=[pairs[first][d][side]-pairs[second][d][side] for d in sorted(common)]
            changes.append(dict(first=first,second=second,track=side,n=len(diff),
               median_first_minus_second=median(diff),first_faster=sum(x>0 for x in diff),
               same=diff.count(0),second_faster=sum(x<0 for x in diff)))
    # Never pair different sessions as if the measurements had been simultaneous.
    repeats=[]
    for old,new in [('54/board/bench04','55/left_forward/left'), ('53/run16','54/board/bench06')]:
        for key in sorted(data[old].keys() & data[new].keys()):
            a,b=data[old][key],data[new][key]
            assert a['rest']==b['rest'] and a['mode']==b['mode']
            repeats.append(dict(first=old,second=new,duty_pm=key[1],rest=a['rest'],
                                first_cps=a['rate'],second_cps=b['rate'],change=b['rate']-a['rate']))
    totals = [cumulative(pairs[k][79]['left'], pairs[k], 60, 79) for k in ('bothF', 'bothB')]
    dest.mkdir(parents=True, exist_ok=True)
    write(dest / 'cumulative.csv', totals)
    write(dest/'sources.csv',audit)
    write(dest/'windows.csv',[row for run in data.values() for row in run.values()])
    write(dest/'pairs.csv',[row for runs in pairs.values() for row in runs.values()])
    write(dest/'summary.csv',table)
    write(dest/'contrasts.csv',changes)
    write(dest/'repeats.csv',repeats)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT)
    analyze(parser.parse_args().out)
