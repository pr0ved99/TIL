"""Recheck the observed counts and the five runs between the three status checks."""
import csv
import json
from pair_window import HERE, read, summarize, check_continuity, DIRECTIONS


def snapshots(name):
    records = [json.loads(line)[1] for line in (HERE/name).read_text().splitlines()]
    assert len(records) == 5
    assert all(a['stm_t_ms'] < b['stm_t_ms'] for a,b in zip(records,records[1:]))
    for r in records:
        assert r['stm_connected'] and not r['stm_stale'] and r['encoder_valid']
        assert all(r[k] == 0 for k in ('left_pwm', 'right_pwm', 'left_cps', 'right_cps'))
        assert all(r[k] == records[0][k] for k in ('left_count', 'right_count', 'boot_id', 'reason'))
    return records[0]


def write_csv(name, entries):
    with (HERE/name).open('w',newline='') as f:
        out = csv.DictWriter(f, list(entries[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(entries)


def report(rows, lo, hi, key):
    active = [r for r in rows if lo <= r[1] <= hi]
    check_continuity(active)
    assert len(active) == hi-lo+1 and all(r[3] == 100 for r in active)
    # Count even the final +/-1 residuals in net displacement, but only use
    # simultaneous motion (at least 100 CPS per track) for the speed windows.
    both = [r for r in active if min(abs(r[4]),abs(r[5])) >= 10]
    check_continuity(both)
    assert all(r[i+4]*DIRECTIONS[key][i]>0 for r in both for i in (0,1))
    assert len(both) >= 12
    start = (len(both)-10)//2
    mid = both[start:start+10]
    peak = max(both, key=lambda r:min(abs(r[4]), abs(r[5])))
    summary = dict(first_kst=active[0][0], direction=key, first_seq=lo, last_seq=hi,
                   net_left=sum(r[4] for r in active), net_right=sum(r[5] for r in active),
                   joint_ms=100*len(both), center_1s_first_seq=mid[0][1],
                   center_1s_left=sum(r[4] for r in mid), center_1s_right=sum(r[5] for r in mid),
                   peak_pair_seq=peak[1], pair_left=peak[4]*10, pair_right=peak[5]*10,
                   left_peak_abs=max(abs(r[4])*10 for r in both),
                   right_peak_abs=max(abs(r[5])*10 for r in both))
    if len(both)>=22:
        summary2 = summarize(both,key)
        summary.update(center_2s_left=summary2['left_cps'],center_2s_right=summary2['right_cps'])
        print('Central 2 s:', summary2)
    else:
        summary.update(center_2s_left=None,center_2s_right=None)
    return summary


def analyze():
    states = [snapshots(name) for name in ('status_after_report.jsonl','recheck_2249.jsonl','status_2250.jsonl')]
    assert len({s['boot_id'] for s in states}) == 1
    assert all(s['state']=='DISARMED' and s['last_seq']==0 for s in states)
    rows = list(read(HERE/'after_report_usb.txt'))
    # Last session begins at 1752 after some old, buffered bytes (1858-1865).
    cut = next(i for i,r in enumerate(rows) if r[1] == 1753 and r[2] == 175732)
    rows = [r for r in rows[cut:] if r[0] < "22:52:35"]
    runs = [(2139,2155,'S'),(2181,2195,'W'),(2217,2231,'W'),(2244,2260,'W'),(2741,2783,'W')]
    out = [report(rows,*args) for args in runs]
    for before, after, subset in zip(states, states[1:], [out[:4],out[4:]]):
        for side in ('left','right'):
            delta = int(after[side+'_count'])-int(before[side+'_count'])
            assert delta == sum(g['net_'+side] for g in subset)
    for r in rows:
        if any(r[4:6]) and not any(a <= r[1] <= b for a,b,_ in runs):
            print('Outside the five runs:', r)
    print('Counter differences match both pairs of status snapshots.')
    write_csv('observed_runs.csv',out)
    cols = ['kst_end','seq','stm_ms','dt_ms','dl','dr','left_cps','right_cps']
    write_csv('intervals.csv',[dict(zip(cols,r)) for r in rows if any(r[4:6])])


if __name__ == '__main__':
    analyze()
