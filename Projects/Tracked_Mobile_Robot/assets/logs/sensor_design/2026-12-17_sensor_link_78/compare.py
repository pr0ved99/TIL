"""Verify the recorded trial separately from the host schedule experiments."""
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/'03_Firmware/tests/duty_bench_candidate'))
from trace62 import decode


def snapshots(file, state, reason, counts, n):
    data = [json.loads(line)[2] for line in (HERE/file).read_text().splitlines()]
    trials = [v for v in data if v.get('kind') == 'pv_state']
    assert trials and len({v['t62'] for v in trials}) == 1
    for v in trials:
        assert (v['boot'], v['owner'], v['sel']) == (3885957078, 1, 1)
        assert (v['phase'], v['reason'], v['ctl'], v['goal']) == ('ABORTED','rx_update','OFF',300)
        assert (v['level'], v['index'], v['updates']) == (90,1,0)
    reports = [v for v in data if v.get('source') == 'STM_UART']
    assert len({s['tel_count'] for s in reports}) == n
    for s in reports:
        assert s['boot_id'] == trials[0]['boot']
        assert s['encoder_valid'] and s['stm_connected'] and not s['stm_stale']
        assert (s['state'],s['reason']) == (state,reason)
        assert (s['left_count'],s['right_count']) == counts
        assert not any(s[k] for k in ('left_pwm','right_pwm','left_cps','right_cps'))
        assert (s['err'],s['drop']) == (1,0)
    return decode(trials[0]['t62'])


def main():
    browser = (HERE/'browser.txt').read_text()
    assert 'OFF / 300 CPS / 보고 0회' in browser
    marks = [int(t) for t in re.findall(r'^(\d+) ms  (?:STOPPING|ABORTED).*?rx_update owner=1 boot=3885957078 session=1$', browser, re.M)]
    assert marks == [83035,83395]
    stop = snapshots('result.jsonl','DISARMED','DISARM',('156','137'),31)
    assert stop == snapshots('status_1.jsonl','DISARMED','DISARM',('156','137'),10)
    assert stop == snapshots('after.jsonl','FAULT','ESTOP_ACTIVE',('157','137'),31)
    assert stop['counts_equal'] and not (stop['invalid'] or stop['skipped'])
    assert (stop['write_to_ack_ms'],stop['write_to_off_ms'],
            stop['write_to_zero_ms'],stop['write_to_pair_ms']) == (20,200,300,400)
    (HERE/'stop.json').write_text(json.dumps(stop,indent=2)+'\n')

    data = {}
    for line in (HERE/'forward_usb.txt').read_text(errors='replace').splitlines():
        m = re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)',line)
        if m and '17:57:29' <= m[1][11:19] <= '17:59:29':
            seq, t, l, r = map(int,m.groups()[1:])
            assert seq not in data
            data[seq] = (t,l,r,m[1][11:23])
    rows = []
    for i in range(269,282):
        t,l,r,stamp = data[i]
        pt,pl,pr,_ = data[i-1]
        assert t-pt == 100
        dl,dr = pl-l, r-pr
        if 272 <= i <= 276:
            assert min(dl,dr) > 0
        else:
            assert (dl,dr) == (0,0)
        rows.append(dict(seq=i,pc_time=stamp,stm_ms=t,from_last_still_ms=t-data[271][0],
                         left_delta=dl,right_delta=dr,left_cps=dl*10,right_cps=dr*10))
    assert sum(x['left_delta'] for x in rows) == 156 and sum(x['right_delta'] for x in rows) == 137
    assert all(d[1:3] == data[276][1:3] for i,d in data.items() if 276 <= i < 1336)
    assert (data[1335][1]-data[1336][1],data[1336][2]-data[1335][2]) == (1,0)
    with (HERE/'intervals.csv').open('w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('OFF 300 CPS · rx_update · left +156, right +137 · release to pair 400 ms')
    for name,n in [('offline.csv',7),('alignment.csv',174)]:
        with (HERE/name).open() as f:
            cases = list(csv.DictReader(f))
        assert len(cases) == 2*n
        for goal in ('300','320'):
            subset = [v for v in cases if v['goal_cps'] == goal]
            assert len(subset) == n and all(v['final_zero']=='True' for v in subset)
            aborts = [v for v in subset if v['phase']=='ABORTED']
            assert len(aborts) == (2 if n == 7 else 7)
            assert all(v['reason']=='rx_update' and v['reports']=='0' and
                       v['received_at_first_update'] in ('11','23') for v in aborts)
            assert all(v['reports']=='47' and v['phase']=='PASS' for v in subset if v not in aborts)
            print(name,goal,'PASS',n-len(aborts),'rx_update',len(aborts))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    main()
