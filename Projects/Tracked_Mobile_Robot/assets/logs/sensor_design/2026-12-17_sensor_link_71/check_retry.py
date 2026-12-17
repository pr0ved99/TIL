"""No device I/O. Compare the saved second OFF result with STM32 USB counts."""
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '03_Firmware/tests/duty_bench_candidate'))
from trace62 import decode


def check():
    rows = [x for _, _, x in map(json.loads, (HERE / 'off_retry_end.jsonl').read_text().splitlines())]
    status = [x for x in rows if x.get('kind') == 'pv_state']
    tel = [x for x in rows if x.get('source') == 'STM_UART']
    assert len(status) == 32 and len(tel) == 33
    first = status[0]
    keep = 'boot owner sel target phase reason index level ctl goal updates t62'.split()
    assert all(all(x[k] == first[k] for k in keep) for x in status)
    assert (first['phase'], first['reason'], first['index'], first['level'],
            first['ctl'], first['goal'], first['updates']) == ('ABORTED','bad_tel',1,70,'OFF',300,1)
    assert all(t['boot_id'] == first['boot'] and t['reason'] == 'ESTOP_ACTIVE' and
               not t['stm_stale'] and all(t[k] == 0 for k in
               ('left_pwm','right_pwm','left_cps','right_cps')) for t in tel)
    timing = decode(first['t62'])
    assert timing['counts_equal'] and timing['write_to_pair_ms'] == 362
    assert all(t['encoder_arm_seq'] == timing['arm_seq'] for t in tel)
    result = {k:first[k] for k in keep if k != 't62'}
    result.update(timing=timing, post_lock_reports=len(tel), saved_results=len(status))
    (HERE / 'retry_trace.json').write_text(json.dumps(result,indent=2)+'\n')
    # The VCP diagnostics and the ESP trace both carry the STM32 millisecond clock.
    enc = []
    for line in (HERE / 'off_retry_usb.txt').read_text().splitlines():
        m = re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)',line)
        if m:
            seq, ms, t3, t5 = map(int, m.groups()[1:])
            if timing['arm_stm'] - 100 <= ms <= timing['second_stm'] + 500:
                enc.append((m[1],seq,ms,t3,t5))
    assert len(enc) >= 16 and all(b[1]==a[1]+1 and 100<=b[2]-a[2]<=101 for a,b in zip(enc,enc[1:]))
    t30,t50 = enc[0][-2:]
    samples = [[*e,t30-e[3],e[4]-t50] for e in enc]
    changes = [b for a,b in zip(samples,samples[1:]) if a[-2:] != b[-2:]]
    assert (changes[0][2],changes[-1][2]) == (377410,377911)
    assert samples[-1][-2:] == [119,98]
    with (HERE/'retry_counts.csv').open('w', newline='') as handle:
        w = csv.writer(handle,lineterminator='\n')
        w.writerow('pc_time,seq,stm_ms,tim3,tim5,left_delta,right_delta'.split(','))
        w.writerows(samples)
    print('USB',len(samples),'samples, changes from',changes[0][2],'to', changes[-1][2],samples[-1][-2:])
    print('ESP ms from DISARM write', [timing[f'write_to_{k}_ms'] for k in ('ack','off','zero','pair')])


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    check()
