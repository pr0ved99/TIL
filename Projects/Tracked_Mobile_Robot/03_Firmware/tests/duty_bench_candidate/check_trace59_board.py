"""Cross-check the saved, single-step left trial against STM reports. Offline only."""
import gzip
import json
from pathlib import Path

from trace58 import summarize

LOG = (Path(__file__).resolve().parents[3] /
       'assets/logs/sensor_design/2026-12-16_sensor_link_59/left_forward')


def inspect():
    with gzip.open(LOG/'observer.jsonl.gz','rt') as stream:
        rows = list(map(json.loads,stream))
    summary = summarize(rows)
    assert summary == json.loads((LOG/'decoded.json').read_text())
    assert summary['phase']=='PASS' and summary['target']==1 and summary['index']==2
    timing = summary['timing']
    assert timing['report_phase']=='START' and not timing['invalid'] and not timing['skipped']
    states = [r for _,_,r in rows if r.get('kind')=='pv_state']
    assert all(('t58' in r)==(r['phase']=='PASS') and 'ticket' not in r for r in states)
    terminal = [r for r in states if r['phase']=='PASS']
    assert len({r['t58'] for r in terminal})==1
    assert all(r['proposed']==100 and r['fresh'] and not any(r[k] for k in
               ('level','left','right','lc','rc')) for r in terminal)
    first = next(t for _,t,r in rows if r.get('phase')=='RUNNING')
    tel = [r for _,t,r in rows if r.get('source')=='STM_UART' and t>=first]
    assert all(r['boot_id']==summary['boot'] and r['stm_connected'] and not r['stm_stale']
               and r['encoder_valid'] and r['err']==r['drop']==0 and r['stm_age_ms']<250
               and r['right_pwm']==r['right_cps']==int(r['right_count'])==0 for r in tel)
    samples = {r['stm_t_ms']:r for r in tel}
    assert list(samples)==list(range(min(samples), max(samples)+1, 100))
    report = samples[timing['tel_stm']]
    assert report['encoder_arm_seq']==timing['arm_seq'] and report['state']=='ARMED'
    assert report['encoder_t_ms']==timing['enc_stm'] and report['encoder_arm_valid']
    assert report['uptime_ms']-report['stm_age_ms']==timing['tel_esp']
    on = [t for t,r in samples.items() if r['left_pwm']]
    assert on==list(range(on[0],on[0]+1000,100))
    assert all(samples[t]['left_pwm']==100 and samples[t]['state']=='ARMED' for t in on)
    pwm_zero = next(t for t in samples if t>on[-1])
    cps_zero = next(t for t,r in samples.items() if t>=pwm_zero and r['left_cps']==0)
    off = samples[timing['off_stm']]
    assert off['reason']=='DISARM' and off['state']=='DISARMED'
    assert off['last_seq']==timing['arm_seq']+4094
    assert off['uptime_ms']-off['stm_age_ms']==timing['off_esp']
    assert timing['off_stm']==timing['zero_stm'] and timing['off_esp']==timing['zero_esp']
    assert samples[cps_zero]['state']=='ARMED' and cps_zero < timing['ack_stm']
    assert 0<=timing['write_to_ack_ms']<=timing['write_to_zero_ms']==timing['write_to_end_ms']<300
    assert all(not r['left_pwm'] and not r['left_cps'] and r['left_count']==off['left_count']
               for t,r in samples.items() if t>=cps_zero)
    count = int(off['left_count'])-int(report['left_count'])
    assert count>0
    print('PASS. Trial starts at RUNNING. Excludes the two manual resets and switch changes.')
    print('Matching t58 records:',len(terminal),'distinct STM reports:',len(samples),
          'max STM report age (ms):',max(r['stm_age_ms'] for r in tel))
    print('Left PWM 100/1000, samples:',len(on),'counts L/R:',count,0)
    print('STM ms: ARM, encoder, report:',timing['arm_stm'],timing['enc_stm'],timing['tel_stm'])
    print('STM ms: first PWM zero, first CPS zero, DISARMED:',pwm_zero,cps_zero,timing['off_stm'])
    print('ESP ms from DISARM attempt to ACK, confirmed zero:',timing['write_to_ack_ms'],
          timing['write_to_zero_ms'])
    for name,reason in [('before','ESTOP_ACTIVE'),('after','DISARM'),('relock','ESTOP_ACTIVE')]:
        snapshots = [json.loads(line)['status'] for line in (LOG/(name+'.jsonl')).read_text().splitlines()]
        assert len(snapshots)==5 and all(r['boot_id']==summary['boot'] and r['reason']==reason
            and not r['stm_stale'] and r['encoder_valid'] and r['stm_connected']
            and all(not r[k] for k in ('left_pwm','right_pwm','left_cps','right_cps','err','drop'))
            for r in snapshots)
        print(name,reason,'five zero-output and zero-speed samples, counts:',
              snapshots[-1]['left_count'],snapshots[-1]['right_count'])


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O.')
    inspect()
