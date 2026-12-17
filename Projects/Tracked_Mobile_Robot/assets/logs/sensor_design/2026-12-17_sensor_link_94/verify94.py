"""Cross-check the four later windows against raw TIM3/TIM5 endpoints and ESP status."""
from analyze94 import snapshots, write_csv
from pair_window import HERE, summarize
from measure import ENC
from later import START, read_later


def main():
    raw = {}
    for line in (HERE/'after_report_usb.txt').read_text(errors='replace').splitlines():
        m = ENC.fullmatch(line)
        if m and m[1][11:23] >= START:
            seq, ms, left, right = map(int, m.groups()[1:])
            assert seq not in raw
            raw[seq] = (ms, left, right)

    rows, groups = read_later()
    assert ''.join(g['direction'] for g in groups) == 'WSDA'
    pre, post = snapshots('check_2252.jsonl'), snapshots('finish.jsonl')
    assert post['reason']=='ESTOP_ACTIVE' and pre['boot_id']==post['boot_id']
    for k, name in ((4,'left_count'), (5,'right_count')):
        assert sum(r[k] for r in rows) == int(post[name])-int(pre[name])
    verified = []
    for g in groups:
        a, b = g['first_seq'], g['last_seq']
        part = [r for r in rows if a<=r[1]<=b]
        assert len(part)==b-a+1 and all(r[3]==100 for r in part)
        check=summarize(part,g['direction'])
        mid = a+(len(part)-20)//2
        t0,l0,r0 = raw[mid-1]
        t1,l1,r1 = raw[mid+19]
        assert t1-t0 == 2000 and check['both_within_5pct_span']
        # 20 x < 1000 counts within the signed half range of TIM3.
        assert max(abs(r[4]) for r in part)<1000
        assert ((l0-l1+32768)%65536-32768)/2 == g['mid_2s_left'] == check['left_cps']
        assert (r1-r0)/2 == g['mid_2s_right'] == check['right_cps']
        assert abs(g['pair_left']) <= g['peak_abs_left'] and abs(g['pair_right']) <= g['peak_abs_right']
        # For each group verify the actual signs against its operator-reported pairing.
        assert all((r[4]>0)==(g['direction'] in 'WD') and
                   (r[5]>0)==(g['direction'] in 'WA') for r in part)
        by_seq = {r[1]:r for r in rows}
        assert all(by_seq[q][4:6]==(0,0) for q in range(b+2,b+7))
        verified.append(dict(direction=g['direction'],mid_first_seq=mid, mid_last_seq=mid+19,
                             **{k:v for k,v in check.items() if k!='direction'}))
    write_csv('central_windows.csv', verified)
    print('4 direction pairs and independent 2 s raw counter checks passed.')
    print('Net USB counts from 22:52:35 agree with the two ESP snapshots.')
    print('5 fresh ESTOP_ACTIVE reports, stationary and PWM zero.')


if __name__=='__main__':
    main()
