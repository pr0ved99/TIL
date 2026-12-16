"""SENSOR-LINK 60. Reconcile a saved W release with controller and observer logs offline."""
import gzip
from itertools import groupby
import json
from pathlib import Path

from trace58 import decode, summarize

LOG = Path(__file__).resolve().parents[3] / 'assets/logs/sensor_design/2026-12-16_sensor_link_60'
PREVIOUS = LOG.parent / '2026-12-16_sensor_link_59/left_forward'


def load(folder, name='observer'):
    with gzip.open(folder / (name + '.jsonl.gz'), 'rt') as stream:
        return list(map(json.loads, stream))


def check_tab(summary, states):
    # Match the operator's session to the owner, never to the observer socket.
    session = f"boot={summary['boot']} session={summary['owner']}"
    entries = []
    for line in (LOG / 'operator.txt').read_text().splitlines():
        stamp, message = line.split(' ms  ', 1)
        entries.append((int(stamp), message))
    times, text = zip(*entries)
    assert list(times) == sorted(times)
    expected = []
    for q, action in enumerate(['LEFT'] + ['HOLD']*5 + ['RELEASE'], 1):
        expected.extend([f"TX {action} q={q} sel=1",
                         f"ACK q={q} accepted=true pass=0 abort=0 {session}"])
    assert [s for s in text if s.startswith(('TX ', 'ACK '))] == expected
    assert [s.split()[0] for s in text[-5:]] == ['TX','ACK','STOPPING','ABORTED','중단']
    for phase in ('RUNNING', 'STOPPING', 'ABORTED'):
        # Chrome logs the first snapshot for each phase. Observer may see more.
        message, = [s for s in text if s.startswith(phase+' ')]
        assert any(message == (
            f"{phase} sel={s['sel']} target={s['target']} index={s['index']} level={s['level']} "
            f"fresh=true PWM={s['left']}/{s['right']} CPS={s['lc']}/{s['rc']} "
            f"{s['reason']} owner={s['owner']} {session}"
        ) for s in states if s['phase']==phase and s['fresh'])
    assert text[-1] == '중단 · 정지 확인 · W 키 해제 · 출력 0 확인'
    intervals = [t-times[-5] for t in times[-4:]]
    assert intervals == [61, 61, 351, 351]
    print('Chrome: 7/7 requests accepted. RELEASE to ACK, STOPPING, ABORTED, UI log (ms):', intervals)


def check_samples(rows, summary):
    timing = summary['timing']
    assert timing['report_phase']=='START' and not timing['invalid'] and not timing['skipped']
    start = next(t for _, t, r in rows if r.get('phase')=='RUNNING')
    samples = {}
    for _, t, r in rows:
        if t < start or r.get('source') != 'STM_UART':
            continue
        assert r['boot_id']==summary['boot'] and r['stm_connected'] and not r['stm_stale']
        assert r['encoder_valid'] and r['err']==r['drop']==0 and 0<=r['stm_age_ms']<250
        assert r['right_pwm']==r['right_cps']==int(r['right_count'])==0
        key = r['stm_t_ms']
        if key in samples:
            assert all(samples[key][k]==r[k] for k in
                       ('tel_count','state','last_seq','left_count','left_cps','left_pwm','encoder_t_ms'))
        samples[key] = r
    assert list(samples)==list(range(86300, 88201, 100))
    arm = samples[timing['tel_stm']]
    assert arm['state']=='ARMED' and arm['encoder_arm_valid'] and arm['encoder_arm_seq']==timing['arm_seq']
    assert timing['arm_stm'] < arm['encoder_t_ms']==timing['enc_stm'] < timing['tel_stm']
    assert (timing['sample_age_ms'], timing['arm_to_report_ms']) == (4, 51)
    for event in ('tel', 'off', 'zero'):
        r = samples[timing[event+'_stm']]
        assert r['uptime_ms'] - r['stm_age_ms'] == timing[event+'_esp']
    assert [t for t,r in samples.items() if r['left_pwm']] == [86900]
    pwm_off = next(t for t,r in samples.items() if t>86900 and not r['left_pwm'])
    zero = next(t for t,r in samples.items() if t>=pwm_off and not r['left_cps'])
    assert pwm_off==timing['off_stm'] and zero==timing['zero_stm']
    for t,r in samples.items():
        if t>=pwm_off:
            assert r['state']=='DISARMED' and r['reason']=='DISARM'
            assert r['last_seq']==timing['arm_seq']+4094
        if t>=zero:
            assert not r['left_cps'] and int(r['left_count'])==70
    assert int(arm['left_count'])==0
    table = [(r['uptime_ms']-r['stm_age_ms']-timing['write_esp'], r['left_pwm'],
              r['left_cps'], int(r['left_count'])) for t,r in samples.items() if 86900<=t<=zero]
    assert table == [(-37,100,0,9), (61,0,280,62), (161,0,420,70), (261,0,0,70)]
    assert [timing['write_to_'+k+'_ms'] for k in ('ack','off','zero','end')] == [20,61,261,261]
    print('STM reports:', len(samples), 'counts L/R: +70/0. ARM to first report: 51 ms, sample age: 4 ms.')
    print('ESP: DISARM attempt to STM ACK 20 ms. (relative ms, left PWM, CPS, count):', table)
    return samples


def inspect():
    rows = load(LOG)
    result = summarize(rows)
    assert result == json.loads((LOG/'decoded.json').read_text())
    assert [result[k] for k in ('phase','reason','target','index','level')]==['ABORTED','released',1,1,100]
    old = summarize(load(PREVIOUS))
    pre = [r for _,_,r in load(LOG, 'preflight') if r.get('kind')=='pv_state']
    assert pre and all(r['phase']=='PASS' and r['owner']==old['owner'] and
                       r['boot']==old['boot'] and decode(r['t58'])==old['timing'] for r in pre)
    assert old['boot']==result['boot'] and old['owner']!=result['owner']
    assert old['timing']['arm_seq']!=result['timing']['arm_seq']
    assert old['timing']['write_to_zero_ms']==91
    states = [r for _,_,r in rows if r.get('kind')=='pv_state']
    assert [k for k,_ in groupby(r['phase'] for r in states)]==['READY','RUNNING','STOPPING','ABORTED']
    end = [r for r in states if r['phase']=='ABORTED']
    assert len(end)==18 and len({r['t58'] for r in end})==1
    assert all(r['fresh'] and not any(r[k] for k in ('proposed','left','right','lc','rc')) for r in end)
    print('59 PASS owner 1 excluded. 60 owner/observer:', result['owner'],result['session'],
          'matching terminal snapshots:', len(end))
    check_tab(result, states)
    samples = check_samples(rows, result)
    for file, reason in [('before','ESTOP_ACTIVE'), ('after','DISARM'), ('relock','ESTOP_ACTIVE')]:
        snapshots = [json.loads(line)['status'] for line in (LOG/(file+'.jsonl')).read_text().splitlines()]
        assert len(snapshots)==5 and all(r['reason']==reason and r['boot_id']==result['boot']
            and r['stm_connected'] and not r['stm_stale'] and r['encoder_valid']
            and not any(r[k] for k in ('left_pwm','right_pwm','left_cps','right_cps','err','drop'))
            for r in snapshots)
        print(file, reason, '5 zero-output/zero-speed readings. Counts L/R:',
              snapshots[-1]['left_count'],snapshots[-1]['right_count'])
    print('PASS. Expected controlled interruption observed (ABORTED/released).')
    return result['timing'], samples


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O.')
    inspect()
