"""Recheck the completed one-second plateaus of the first lifted forward runs."""
from pathlib import Path
import sys

from levels import plateaus, samples

# live3 and live8 were released mid-step. Exclude the two partial plateaus.
RUNS = (
    ('live', range(90, 93), False, None),
    ('live2', range(100, 59, -1), False, None),
    ('live3', range(60, 67), True, 67),
    ('live8', range(67, 72), False, 72),
    ('live10', range(67, 76), True, None),
)


def zero(row):
    return row[3:5] == [0, 0] and row[12] == row[15] == 0 and row[9]


def verify(folder):
    total = 0
    for name, values, restart, partial in RUNS:
        path = folder / (name + '.jsonl')
        if not path.exists():
            path = path.with_suffix('.jsonl.gz')
        rows = list(plateaus(samples([path])))
        assert zero(rows[0]), (name, rows[0])
        for index, value in enumerate(values):
            i = 1 + index * (2 if restart else 1)
            row = rows[i]
            assert row[2:6] == ['ARMED', value, value, 10], (name, row)
            assert row[8:10] == [100, True] and row[7] - row[6] == 900, (name, row)
            assert all(row[k] > 0 for k in (10, 12, 13, 15)), (name, row)
            if restart:
                assert zero(rows[i+1]), (name, rows[i+1])
            total += 1
        if partial is not None:
            assert rows[-1][3:5] == [partial, partial] and rows[-1][5] < 10, name
        else:
            assert zero(rows[-1]), name
        print(name, values[0], 'to', values[-1], 'restart' if restart else 'continuous',
              'complete', len(values), 'excluded', partial)
    print(total, 'complete levels,', total * 10, 'fresh nonzero PWM samples')


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
