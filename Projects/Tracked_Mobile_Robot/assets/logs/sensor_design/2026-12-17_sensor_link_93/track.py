"""Read stored STM USB measurements. Runs without a connection to the robot."""
import sys
import csv
import json
from pathlib import Path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.with_name('2026-12-17_sensor_link_90')))
from measure import ENC, read

LABELS = {(1,1):'W',(-1,-1):'S',(-1,1):'A',(1,-1):'D'}


def drive_intervals(rows):
    """Separate changes with 0.5 s of quiet. Do not join across a reset or sample gap."""
    segment=[]
    for row in rows:
        if segment and (row[1]!=segment[-1][1]+1 or row[2]-segment[-1][2]!=row[3]):
            yield segment
            segment=[]
        if not segment and row[4:6]==(0,0):
            continue
        segment.append(row)
        if len(segment)>5 and all(y[4:6]==(0,0) for y in segment[-5:]):
            yield segment
            segment=[]
    if segment:
        yield segment


def summary(part):
    last = max(i for i,row in enumerate(part) if any(row[4:6]))
    delta=[sum(row[j] for row in part) for j in (4,5)]
    sign=tuple((d>0)-(d<0) for d in delta)
    common=[row for row in part if all(row[4+j]*sign[j]>0 for j in (0,1))]
    return dict(start_bin_end=part[0][0],last_bin_end=part[last][0],first_seq=part[0][1],
                last_seq=part[last][1],bins=last+1,left=delta[0],right=delta[1],
                matching_bins=len(common),pattern=LABELS.get(sign,'-') if last else 'isolated',
                following_quiet_bins=len(part)-1-last,
                left_peak_abs_cps=max(abs(row[6]) for row in part),
                right_peak_abs_cps=max(abs(row[7]) for row in part))


def verify(parts, groups):
    """Compare signed sums with independent raw timer endpoints since the last boot."""
    raw = {}
    for line in (root/'stm_usb.txt').read_text(errors='replace').splitlines():
        match = ENC.fullmatch(line)
        if match:
            seq, _, left, right = map(int, match.groups()[1:])
            if seq == 1:
                raw.clear()
            raw[seq] = (left, right)

    runs = [(p, g) for p, g in zip(parts, groups) if g['bins'] > 1]
    assert len(runs) == 4
    for (part, g), key in zip(runs, 'WSAD'):
        first, last = g['first_seq'], g['last_seq']
        assert g['pattern'] == key and g['bins'] == last-first+1 == 12
        assert all(row[3] == 100 for row in part)
        signs = (1 if key in 'WD' else -1, 1 if key in 'WA' else -1)
        assert all(row[4+j] * signs[j] > 0 for row in part[:11] for j in (0, 1))
        assert max(map(abs, part[11][4:6])) <= 2 and g['following_quiet_bins'] >= 4
        # No counter wraps in these short runs.
        start, end = raw[first-1], raw[last]
        assert (start[0]-end[0], end[1]-start[1]) == (g['left'], g['right'])
    isolated = [(g['first_seq'], g['left'], g['right']) for g in groups if g['bins'] == 1]
    assert isolated == [(5486, 0, -1), (1767, 1, 1)]
    final = [json.loads(line)[1] for line in (root/'finish_223313.jsonl').read_text().splitlines()]
    assert len(final) == 5
    assert all(a['stm_t_ms'] < b['stm_t_ms'] for a, b in zip(final, final[1:]))
    for state in final:
        assert state['stm_connected'] and not state['stm_stale'] and state['encoder_valid']
        assert state['reason'] == 'ESTOP_ACTIVE'
        assert all(state[k] == 0 for k in ('left_pwm','right_pwm','left_cps','right_cps'))
        assert (int(state['left_count']), int(state['right_count'])) == (48, -283)
    assert (raw[1][0]-raw[max(raw)][0], raw[max(raw)][1]-raw[1][1]) == (48, -283)
    print('Verified 4 direction pairs, 2 isolated changes, 5 fresh stopped reports.')


def table(name,rows):
    with (root/name).open('w') as file:
        out=csv.DictWriter(file,list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


if __name__=='__main__':
    rows=list(read(root/'stm_usb.txt'))
    if not rows: raise SystemExit('no records')
    parts=list(drive_intervals(rows))
    groups=[summary(p) for p in parts]
    verify(parts, groups)
    for row in groups[-10:]:
        print(*row.values())
    print('Last',rows[-1],'valid intervals',len(rows))
    if '--save' in sys.argv:
        if groups: table('observed.csv',groups)
        cols='kst_end seq stm_ms dt_ms left_counts right_counts left_cps right_cps'.split()
        table('changes.csv',[dict(zip(cols,row)) for row in rows if any(row[4:6])])
