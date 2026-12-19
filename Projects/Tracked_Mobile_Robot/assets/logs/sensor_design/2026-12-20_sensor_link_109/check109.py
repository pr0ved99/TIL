"""Check the recorded attempt using only the saved USB, HTTP, ESP32 and browser files."""
import csv
import json
from pathlib import Path
import re
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[3] / '03_Firmware/tests/duty_bench_candidate'))
from trace62 import decode


def records(name):
    return list(map(json.loads, (here / name).read_text().splitlines()))


def check():
    browser = (here / 'browser.txt').read_text()
    states = [s for _, _, s in records('end.jsonl') if s.get('kind') == 'pv_state']
    result = states[0]
    assert len(states) == 16 and all(s == result for s in states)
    assert all(result[k] == v for k, v in dict(ctl='PI_R280', goal=500, goalR=290,
               updates=14, phase='ABORTED', index=1, reason='released', capL=0,
               capR=2, lc=0, rc=0, left=0, right=0, fresh=True).items())
    assert f"boot={result['boot']} session={result['owner']}" in browser
    assert '우 320 CPS / 보고 12회' in browser
    assert [max(280, 500-15*n) for n in [12, 14, 15]] == [320, 290, 280]
    def at(message):
        return int(re.search(r'^(\d+) ms  ' + message, browser, re.M)[1])
    assert at('ACK q=19') - at('TX HOLD q=19') == 361
    assert at('TX HOLD q=19') < at('TX RELEASE q=20') < at('ACK q=19')
    assert at('상태 수신 지연') < at('ACK q=20') <= at('STOPPING') < at('ABORTED')

    info = decode(result['t62'])
    assert info['counts_equal'] and not info['skipped'] and not info['invalid']
    assert info['write_to_pair_ms'] == 328
    (here / 'stop_time.json').write_text(json.dumps(info, indent=2)+'\n')
    for name, reason, left in [('025546', 'DISARM', 862), ('025609', 'ESTOP_ACTIVE', 862),
                               ('025650', 'ESTOP_ACTIVE', 863)]:
        entries = records('telemetry_' + name + '.jsonl')
        assert len(entries) == len({x['tel_count'] for _, x in entries}) == 5
        for _, x in entries:
            assert x['boot_id'] == result['boot'] and x['encoder_arm_seq'] == info['arm_seq']
            assert x['reason'] == reason and x['encoder_valid'] and not x['stm_stale']
            assert (int(x['left_count']), int(x['right_count'])) == (left, 614)
            assert not any(x[k] for k in ('left_pwm','right_pwm','left_cps','right_cps','drop','err'))

    rows = []
    for line, text in enumerate((here / 'stm_usb.txt').read_text().splitlines(), 1):
        m = re.fullmatch(r'\S+ ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)', text)
        if m:
            rows.append((line, *map(int, m.groups())))
    intervals = []
    for a, b in zip(rows, rows[1:]):
        assert b[1] == a[1]+1
        dt, dl, dr = b[2]-a[2], a[3]-b[3], b[4]-a[4]
        if 375 <= b[1] <= 402:
            assert dt == 100
            intervals.append((*b[:3], dl, dr, dl*10, dr*10))
        if 379 <= b[1] <= 397:
            assert dl > 0 and dr > 0
        else:
            assert (dl, dr) == (int(b[1] == 921), 0)
    assert tuple(sum(row[i] for row in intervals) for i in (3, 4)) == (862, 614)
    with (here / 'intervals.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['usb_line','seq','t_ms','delta_L','delta_R','cps_L','cps_R'])
        writer.writerows(intervals)
    print('PI_R280, browser 12 -> 320, board 14 -> 290. 15th update missing.')
    print('19 positive 100 ms windows, +862/+614 counts. DISARM to second zero', info['write_to_pair_ms'], 'ms')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    check()
