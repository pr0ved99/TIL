"""Compare completed one-second plateaus. No extrapolation across missing levels."""
import csv
from itertools import groupby
from statistics import median
import sys


def complete(rows):
    result = {}
    for row in rows:
        if row['valid_full_step'] != 'True':
            continue
        if row['mode'] in {'RESTART', 'RDOWN'} and row['from_rest'] != 'True':
            continue
        key = row['mode'], int(row['duty_pm']), row['track']
        if key in result:
            raise ValueError(f"Compare repetitions separately: duplicate {key}")
        result[key] = row
    return result


def compare(rows):
    data = complete(rows)
    for mode, duty in sorted({(m,d) for m,d,t in data}):
        for condition, left, right in (('paired','both','both'),('single','left','right')):
            l = data.get((mode, duty, left))
            r = data.get((mode, duty, right))
            if l is None or r is None:
                continue
            a, b = int(l['left_tail_cps']), int(r['right_tail_cps'])
            yield (condition, mode, duty, l['run'], r['run'], a, b, b-a)


def group(row):
    return row[0], row[1], 'F' if row[2] > 0 else 'R'


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('condition','mode','duty_pm','left_run','right_run',
                     'left_tail_cps','right_tail_cps','right_minus_left_cps'))
    for filename in sys.argv[1:]:
        with open(filename) as stream:
            pairs = sorted(compare(csv.DictReader(stream)), key=group)
        writer.writerows(pairs)
        for name, items in groupby(pairs, group):
            points = list(items)
            if name[0] == 'paired':
                points = [p for p in points if 60 <= abs(p[2]) <= 75]
            if not points:
                continue
            d = [p[-1] for p in points]
            values = [abs(p[2]) for p in points]
            print(*name, min(values), max(values), 'n',len(d),
                  'R faster',sum(v>0 for v in d), 'ties',d.count(0),
                  'median(R-L)',median(d), file=sys.stderr)
