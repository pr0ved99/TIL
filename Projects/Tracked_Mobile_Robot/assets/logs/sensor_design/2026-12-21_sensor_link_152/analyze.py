"""Recheck the air run files and match STM32 time and counts to USB."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from motor_bench import recover, summarize, FIELDS


def check(condition, message):
    if not condition:
        raise ValueError(message)


def usb_counts():
    with (HERE / 'usb.csv').open() as stream:
        data = list(csv.DictReader(stream))
    counts = []
    for x in data:
        ms, left, right = (int(x[k]) for k in ('stm_ms', 'tim3', 'tim5'))
        if not counts:
            check((left, right) == (32768, 2147483648), 'initial counter')
            L = R = 0
        else:
            check(ms > counts[-1][0], 'USB reset')
            L += (prev_l-left+2**15) % 2**16 - 2**15
            R += (right-prev_r+2**31) % 2**32 - 2**31
        counts.append((ms, L, R))
        prev_l, prev_r = left, right
    return counts


def trial(log, usb):
    meta, rows = recover(log)
    check(meta['terminal'] in ('PASS', 'ABORTED') and not meta['pi'] and meta['value']==90
          and meta['side'] in (1, 2) and meta['run']==30 and not meta['rest'],
          'expected a verified 90 per mille trial')
    summary, = summarize(meta, rows)
    side = meta['side']
    sign, = meta['signs']
    states = [x for _, x in log['states'] if x['sel']==log['sel']]
    start = next(x['edge'] for x in states if x['index']==1)
    stop = next((x['edge'] for x in states if x['index']==2), None)
    stopped = next(x['tick'] for x in states if x['tick']>start and not x['left'] and not x['right'])
    a, b = [tuple(map(int, x['counts'])) for x in (states[0], states[-1])]
    check(states[0]['index']==0 and states[-1]['tick']>=stopped, 'need both endpoints')
    before = max(x for x in usb if x[0]<=start)
    after = min(x for x in usb if x[0]>=states[-1]['tick'])
    check(start-before[0]<=250 and after[0]-states[-1]['tick']<=250, 'USB endpoints')
    check(before[1:]==a and after[1:]==b, 'USB totals differ')
    span = [x for x in usb if before[0]<=x[0]<=after[0]]
    check(all(x[3-side]==before[3-side] for x in span), 'inactive track moved')
    count = b[side-1]-a[side-1]
    check(sign*count>0, 'overall direction')
    # Only compare complete runs. The first zero report bounds the abort time.
    complete = meta['terminal']=='PASS'
    initial = end_count = end_ms = None
    steady = []
    if complete:
        # Use the first active encoder report as in trials 147 and 148.
        first, last = rows[0], rows[3]
        check(last[4]-first[4]==300, 'initial encoder window')
        initial = round(sign*(last[4+side]-first[4+side])*1000/300, 2)
        end_count = sign*(last[4+side]-a[side-1])
        end_ms = last[4]-start
        steady = [abs(r[6+side]) for r in rows if r[2]>=1000]
    summary.update(result=meta['terminal'], reason=meta['reason'],
                   first_enc_ms=rows[0][4]-start, end_enc_ms=end_ms,
                   initial_cps=initial, count_at_end=end_count, start_stm_ms=start,
                   duration_ms=stop-start if complete else None,
                   first_zero_report_ms=stopped-start, count_to_rest=count,
                   min_cps_after_1s=min(steady, default=None),
                   max_cps_after_1s=max(steady, default=None),
                   max_report_gap_ms=max(y[3]-x[3] for x,y in zip(rows,rows[1:])),
                   max_usb_gap_ms=max(y[0]-x[0] for x,y in zip(span,span[1:])))
    return summary, rows


def main():
    usb = usb_counts()
    runs = []
    for path in HERE.glob('motorbench-*.json'):
        summary, rows = trial(json.loads(path.read_text()), usb)
        runs.append((summary, rows, path.name))
    runs.sort(key=lambda run: run[0]['start_stm_ms'])
    expected = [('LF','PASS'), ('LR','PASS'), ('RF','PASS'), ('RR','ABORTED')]
    check([(x['track']+x['direction'], x['result']) for x, _, _ in runs]==expected,
          'unexpected trial list')
    last = json.loads((HERE/runs[-1][2]).read_text())
    check(last['states'][-1][1]['reason']=='stopped', 'unexpected abort reason')
    base = next(int(x['counts'][1]) for _,x in last['states'] if x['sel'])
    timeline = {}
    for _,x in last['states']:
        if x['index']!=1 or x['tick']<x['edge']:
            continue
        offset = x['tick']-x['edge']
        point = (x['phase'],x['right'],x['rc'],int(x['counts'][1])-base)
        check(timeline.setdefault(offset,point)==point, 'conflicting right reverse samples')
    with (HERE/'right_reverse.csv').open('w') as stream:
        w = csv.writer(stream, lineterminator='\n')
        w.writerow(('ms','phase','pwm_R','cps_R','signed_count_from_start'))
        w.writerows((ms,*point) for ms,point in timeline.items())
    with (HERE/'summary.csv').open('w') as out, (HERE/'samples.csv').open('w') as raw:
        w = csv.DictWriter(out, fieldnames=[*runs[0][0], 'source'], lineterminator='\n')
        w.writeheader()
        v = csv.writer(raw, lineterminator='\n')
        v.writerow(('run', *FIELDS))
        for summary, rows, name in runs:
            w.writerow(dict(**summary, source=name))
            key = summary['track']+summary['direction']
            v.writerows((key,*r) for r in rows)
            print(key, summary['samples'], summary['mean_after_1s'], summary['count_to_rest'])


if __name__ == '__main__':
    main()
