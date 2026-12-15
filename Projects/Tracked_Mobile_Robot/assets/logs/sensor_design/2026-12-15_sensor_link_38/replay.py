"""Read-only SENSOR-LINK-38 replay. No network, hardware or motion interface."""
import json
from itertools import groupby
from statistics import median

from analyze import analyze, records


def first_pause(rows, side, threshold):
    """Within a constant positive PWM segment, look for lost encoder progress."""
    run = 0
    rolling = False
    for prev, cur in zip(rows, rows[1:]):
        delta = int(cur[side+'_count']) - int(prev[side+'_count'])
        if cur[side+'_cps'] > 0 and delta > 0:
            rolling = True
        if rolling and delta == 0 and cur[side+'_cps'] == 0:
            run += 1
            if run == threshold:
                return cur
        else:
            run = 0
    return None


def replay():
    summary = analyze()
    reports = [r['status'] for r in records('direct') if 'status' in r]
    assert len({r['boot_id'] for r in reports}) == 1
    by_tel = {r['tel_count']:r for r in reports}
    assert summary['common_different'] == 0
    assert len(summary['trials']) == 5
    covered = set()
    out = []
    for trial in summary['trials']:
        assert trial['matched'] == trial['samples'] and trial['continuous_tel']
        assert trial['disarm_ok'] and trial['four_quiet_after_disarm']
        assert trial['missing_results'] == 0
        stop = by_tel[trial['disarm_tel']]
        arm = [by_tel[i] for i in range(trial['tel_first'],trial['disarm_tel'])]
        for s in arm:
            assert s['state']=='ARMED' and s['encoder_arm_seq']==trial['arm_seq']
            assert s['stm_connected'] and not s['stm_stale'] and s['encoder_valid']
            assert s['encoder_arm_valid'] and s['err']==s['drop']==s['w_mradps']==0
            assert s['vx_mmps'] in trial['sent_vx_mmps'] and s['vx_mmps']>=0
            pwm = s['vx_mmps'] * 150 // 100
            assert s['right_pwm']==pwm and s['left_pwm']==(pwm*960+500)//1000
            covered.add(s['tel_count'])
        for a,b in zip(arm,arm[1:]+[stop]):
            assert 85 <= b['stm_t_ms']-a['stm_t_ms'] <= 115
            assert 80 <= b['encoder_t_ms']-a['encoder_t_ms'] <= 120
        if trial['reason']=='not_stationary':
            assert trial['rest_samples']==3 and trial['sent_vx_mmps']==[0]
            assert all(s['left_cps']==s['right_cps']==0 for s in arm)
            continue
        assert trial['four_rest_confirmed']
        segments = [(v,list(group)) for v,group in groupby(arm,lambda s:s['vx_mmps']) if v]
        expected = ([100] if trial['mode']=='reduce' else []) + [trial['request_mmps']]
        assert [v for v,group in segments]==expected
        rows = segments[-1][1]
        tail = [s for s in rows if s['stm_t_ms']-rows[0]['stm_t_ms']>=500]
        item = dict(mode=trial['mode'], request=trial['request_mmps'],
                    target_tel=[rows[0]['tel_count'],rows[-1]['tel_count']],
                    tail_samples=len(tail), flags=[])
        for side in ['left','right']:
            item[side+'_median_cps'] = median(s[side+'_cps'] for s in tail)
            item[side+'_zeros'] = sum(s[side+'_cps']==0 for s in tail)
            for threshold in [2,3,4]:
                hit = first_pause(rows,side,threshold)
                if hit:
                    item['flags'].append(dict(side=side,threshold=threshold,tel=hit['tel_count'],
                        since_target_ms=hit['stm_t_ms']-rows[0]['stm_t_ms'],
                        until_recorded_disarm_ms=stop['stm_t_ms']-hit['stm_t_ms']))
        out.append(item)
    assert all(not (s['left_pwm'] or s['right_pwm']) or tel in covered
               for tel,s in by_tel.items())
    return out


if __name__ == '__main__':
    print(json.dumps(replay(), indent=2))
