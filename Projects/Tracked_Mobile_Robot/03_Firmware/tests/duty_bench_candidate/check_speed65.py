"""Replay the saved runs and cross-check 65 against earlier, independent exports."""
import csv
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from compare_speed65 import BASE, MAIN, OUT, PREFIX, analyze, source


def read(path):
    with path.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def folder(number):
    return BASE / (PREFIX + str(number))


def audit_sources():
    archives = {
        '53': folder(53) / 'raw.sha256',
        '54': folder(54) / 'board/evidence.sha256',
        '55': folder(55) / 'left_forward/evidence.sha256',
        '59': folder(59) / 'evidence.sha256',
        '64': folder(64) / 'evidence.sha256',
    }
    rows = read(OUT / 'sources.csv')
    archived = 0
    for row in rows:
        name = row['run']
        path = source(name)
        value = sha256(path.read_bytes()).hexdigest()
        assert value == row['sha256']
        manifest = archives.get(name.split('/')[0])
        if manifest:
            relative = path.relative_to(manifest.parent if name[:2] in ('54', '64')
                                        else BASE.parents[2])
            assert f'{value}  {relative}' in manifest.read_text().splitlines(), name
            archived += 1
    assert len(rows) == 24 and archived == 21
    print('PASS 24 input digests, 21 also checked against older manifests')
    board = [x for x in rows if x['run'].startswith('54/board/')]
    assert len(board) == 8 and all(int(x['excluded']) == 1 for x in board)
    assert sum(int(x['full_steps']) for x in board) == 379
    print('PASS 54 lifted runs 8, full levels 379, excluded 8')


def check_pairs():
    pairs = read(OUT / 'pairs.csv')
    board = folder(54) / 'board'
    # Regenerate the older statistic (median of five CPS reports) for every pair.
    legacy = {}
    for path in (board / 'forward_pairs.csv', board / 'reverse_pairs.csv',
                 folder(53) / 'equal_duty.csv'):
        for row in read(path):
            if row['mode'] == 'UP':
                continue
            key = (row['left_run'], row['right_run'], row['mode'], row['duty_pm'])
            assert key not in legacy
            legacy[key] = tuple(int(row[f]) for f in
                                ('left_tail_cps', 'right_tail_cps', 'right_minus_left_cps'))
    assert len(pairs) == len(legacy) == 331
    for p in pairs:
        key = tuple(Path(p[k]).name + '.jsonl.gz' for k in ('left', 'right'))
        assert legacy.pop((*key, p['mode'], p['duty_pm'])) == (
            float(p['tail_L']), float(p['tail_R']), float(p['tail_difference']))
    assert not legacy
    print('PASS previous CPS medians and differences for 331 pairs (175 in 54, 156 in 53 export)')
    for group, gap, wins in zip(MAIN, (-24, -58, 4, -30), (30, 37, 17, 36), strict=True):
        selected = [p for p in pairs if p['group'] == group and 61 <= abs(int(p['duty_pm'])) <= 99]
        assert len(selected) == 39 and len({p['duty_pm'] for p in selected}) == 39
        assert all(p['rest'] == str(int(group.endswith('R'))) for p in selected)
        diffs = [float(p['R']) - float(p['L']) for p in selected]
        assert median(diffs) == gap and sum(d < 0 for d in diffs) == wins
    print('PASS matched 54 data 4 x 39 levels, medians R-L = -24, -58, +4, -30 CPS')
    windows = read(OUT / 'windows.csv')
    for row in read(folder(64) / 'compare.csv'):
        values = [w for w in windows if w['run'] == row['source'] and w['duty_pm'] == '100']
        assert len(values) == 1
        w = values[0]
        for k, prior in [('first_tel', 'first_tel'), ('count5', 'on5'), ('count10', 'on10'),
                         ('delta', 'delta_500ms')]:
            assert w[k] == row[prior] and w['dt_ms'] == '500'
    print('PASS 64 export three 500 ms changes = 288, 312, 278 counts')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    audit_sources()
    check_pairs()
    totals = read(OUT / 'cumulative.csv')
    assert [(int(x['reports']), int(x['dt_ms']), int(x['L_delta']), int(x['R_delta']))
            for x in totals] == [(200, 19900, 6325, 6735), (200, 19895, 5305, 6139)]
    print('PASS continuous paired runs, R-L = +410 and +834 counts in 200 reports each')
    with TemporaryDirectory() as tmp:
        analyze(Path(tmp))
        outputs = list(Path(tmp).glob('*.csv'))
        assert len(outputs) == 7
        for path in outputs:
            assert path.read_bytes() == (OUT / path.name).read_bytes(), path.name
    print('PASS all seven CSV files identical after offline replay')
