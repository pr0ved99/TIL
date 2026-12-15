"""Replay the four driven SENSOR-LINK-38 intervals at their original TEL rate."""
import csv
import json
import sys
from pathlib import Path

LOGS = Path(__file__).resolve().parents[3] / 'assets/logs/sensor_design'
CAPTURE = LOGS / '2026-12-15_sensor_link_38'
sys.path.insert(0, str(CAPTURE))
from replay import records, replay

SIDES = ('left', 'right')


def analyze_38():
    # replay() checks both paths, intervening seqs, encoder validity, and the
    # rejected preparation. It excludes the attempt that never left zero.
    trials = replay()
    assert trials == json.loads((CAPTURE / 'replay.json').read_text())
    reports = {s['tel_count']: s for r in records('direct') if (s := r.get('status'))}
    for trial in trials:
        a, b = trial['target_tel']
        start = reports[a]['stm_t_ms']
        initial = trial['mode'] == 'start'
        assert reports[a-1]['vx_mmps'] == (0 if initial else 100)
        assert reports[b+1]['left_pwm'] == reports[b+1]['right_pwm'] == 0
        for side in SIDES:
            def sample(i):
                after, before = reports[i], reports[i-1]
                assert after['encoder_valid'] and not after['stm_stale'] and after['stm_connected']
                assert not after['drop'] and not after['err']
                assert after['stm_t_ms'] - before['stm_t_ms'] == 100
                assert 80 <= after['encoder_t_ms'] - before['encoder_t_ms'] <= 120
                delta = int(after[side+'_count']) - int(before[side+'_count'])
                return delta, after[side+'_cps']

            def age(i):
                return reports[i]['stm_t_ms'] - start

            # Omit the mixed interval at entry, including the previous PWM.
            good = quiet = 0
            paired = gap = stopped = None
            for i in range(a+1, b+1):
                delta, cps = sample(i)
                directed = delta > 0 and cps > 0
                good = good + 1 if directed else 0
                quiet = quiet + 1 if delta == cps == 0 else 0
                if initial and good == 2 and age(i) <= 500:
                    paired = age(i)
                if age(i) >= 500 and not directed and gap is None:
                    gap = age(i)
                if quiet >= 3 and stopped is None:
                    stopped = age(i)
            assert age(b) >= 1000
            # Do not infer a physical stop instant from the zero-PWM row.
            # Check six further 100 ms observations after that row.
            post = []
            for i in range(b+2, b+8):
                assert reports[i]['left_pwm'] == reports[i]['right_pwm'] == 0
                post.append(sample(i))
            assert post[1:] == [(0, 0)] * 5
            yield dict(mode=trial['mode'], request_mmps=trial['request'], side=side,
                       pwm_permille=reports[a][side+'_pwm'], first_tel=a, last_tel=b,
                       start_pair_ms=paired, first_gap_after_500_ms=gap, third_quiet_ms=stopped,
                       tail_median_cps=trial[side+'_median_cps'], zero_tel=b+1,
                       delta_at_100_ms=post[0][0], cps_at_100_ms=post[0][1],
                       first_quiet_ms=next(n*100 for n, pair in enumerate(post, 1) if pair == (0, 0)))


def run(out):
    rows = list(analyze_38())
    assert len(rows) == 8
    assert [x['start_pair_ms'] for x in rows] == [200]*4 + [None]*4
    assert [x['first_gap_after_500_ms'] for x in rows] == [None,900,None,None,None,None,None,500]
    assert [x['third_quiet_ms'] for x in rows] == [None,1200,None,None,None,None,None,500]
    assert all(x['first_quiet_ms'] == 200 for x in rows)
    for x in rows:
        print('TEL', *x.values())
    if out:
        out.mkdir(parents=True, exist_ok=True)
        with (out/'observations.csv').open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    return rows
