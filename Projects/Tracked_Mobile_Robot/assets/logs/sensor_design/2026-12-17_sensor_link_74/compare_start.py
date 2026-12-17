"""Compare forward starts at the fifth powered telemetry sample, without device I/O."""
import csv
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / '2026-12-16_sensor_link_52'
OFF = HERE.parent / '2026-12-17_sensor_link_71'


def sample(path, pm, earliest=0):
    reports = {}
    with (gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()) as stream:
        for line in stream:
            stamp, _, x = json.loads(line)
            if x.get('source') == 'STM_UART' and x['stm_t_ms'] >= earliest:
                reports.setdefault((x['boot_id'], x['tel_count']), (stamp, x))
    rows = list(reports.values())
    starts = [i for i, (_, x) in enumerate(rows) if i and
              (x['left_pwm'], x['right_pwm']) == (pm, pm) and
              rows[i-1][1]['left_pwm'] == rows[i-1][1]['right_pwm'] == 0]
    if len(starts) != 1:
        raise ValueError((path, 'expected one identifiable start', len(starts)))
    i, = starts
    base = rows[i-1][1]
    assert base['left_cps'] == base['right_cps'] == 0 and base['encoder_valid']
    result = []
    for j, (stamp, x) in enumerate(rows[i:i+5], 1):
        assert all(base[k] == x[k] for k in ('boot_id', 'drop', 'err'))
        assert x['tel_count'] == base['tel_count'] + j and x['encoder_valid']
        assert x['stm_t_ms'] == base['stm_t_ms'] + 100*j
        assert x['left_pwm'] == x['right_pwm'] == pm and x['state'] == 'ARMED'
        counts = [int(x[k])-int(base[k]) for k in ('left_count','right_count')]
        result.append([str(path.relative_to(HERE.parent)),pm,j,stamp,x['stm_t_ms'],
                       x['encoder_t_ms'],*counts,x['left_cps'],x['right_cps']])
    assert len(result) == 5
    print(path.name, pm, 'change by 5th report', result[-1][6:8])
    return result


if __name__ == '__main__':
    arm = json.loads((OFF / 'forward_off_trace.json').read_text())['timing']['arm_stm']
    tests = [(OLD/'live10.jsonl.gz',70), (OFF/'forward_off.jsonl.gz',70,arm),
             (OLD/'live.jsonl.gz',90), (OLD/'live2.jsonl.gz',100)]
    data = [row for case in tests for row in sample(*case)]
    with (HERE / 'start_samples.csv').open('w',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow('source,pm,report,pc_time,stm_ms,enc_ms,left_delta,right_delta,left_cps,right_cps'.split(','))
        out.writerows(data)
