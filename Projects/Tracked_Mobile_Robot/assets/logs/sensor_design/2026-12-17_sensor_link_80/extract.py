"""Extract only the two forward runs. Run from any directory with python3 -B."""
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/'03_Firmware/tests/duty_bench_candidate'))
from trace62 import decode


def extract():
    # Opening the port also delivered old data. Use the PC minute and
    # sequence together, and check the MCU clock throughout both windows.
    rows = {}
    for line in (HERE/'forward_usb.txt').read_text(errors='replace').splitlines():
        m = re.fullmatch(r'(2026-12-17T18:28:\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)', line)
        if m:
            i, tick, l, r = map(int, m.groups()[1:])
            assert i not in rows
            rows[i] = (tick, l, r, m[1])
    for i in range(1901, 2338):
        assert rows[i][0] - rows[i-1][0] == 100

    intervals = []
    for tag, first, last, expected in [('OFF', 1903, 1953, (1628, 1259)), ('P', 2314, 2333, (622, 523))]:
        assert rows[first-2][1:3] == rows[first-1][1:3]
        assert rows[last][1:3] == rows[last+1][1:3] == rows[last+2][1:3]
        for i in range(first, last+3):
            tick, left, right, stamp = rows[i]
            t, l, r, _ = rows[i-1]
            assert l >= left and right >= r
            intervals.append(dict(mode=tag, seq=i, pc=stamp, stm_ms=tick,
                                  from_first_change_ms=tick-rows[first][0],
                                  left_delta=l-left, right_delta=right-r,
                                  left_cps=(l-left)*10, right_cps=(right-r)*10))
        total = (rows[first-1][1]-rows[last][1], rows[last][2]-rows[first-1][2])
        assert total == expected
        print(tag, 'count changes', total, 'first to last ms', rows[last][0]-rows[first][0])
    assert (rows[1908][1]-rows[1948][1], rows[1948][2]-rows[1908][2]) == (1284, 976)
    with (HERE/'intervals.csv').open('w', newline='') as f:
        table = csv.DictWriter(f, fieldnames=list(intervals[0]))
        table.writeheader()
        table.writerows(intervals)


def stopped():
    data = [json.loads(l)[2] for l in (HERE/'after.jsonl').read_text().splitlines()]
    pv = [x for x in data if x.get('kind') == 'pv_state']
    tel = [x for x in data if 'stm_t_ms' in x]
    assert pv and tel
    for x in tel:
        assert x['boot_id'] == 401267494 and x['reason'] == 'ESTOP_ACTIVE'
        assert x['stm_connected'] and not x['stm_stale'] and x['encoder_valid']
        assert not any(x[k] for k in ('left_pwm','right_pwm','left_cps','right_cps'))
    for x in pv:
        assert (x['boot'], x['owner'], x['ctl'], x['goal']) == (401267494, 2, 'P', 320)
        assert (x['phase'], x['reason'], x['updates'], x['index']) == ('ABORTED', 'rx_update', 15, 1)
    diag = decode(pv[-1]['t62'])
    assert diag['counts_equal'] and not diag['invalid'] and not diag['skipped']
    assert diag['arm_seq'] == tel[-1]['encoder_arm_seq']
    (HERE/'stop.json').write_text(json.dumps(diag, indent=2)+'\n')
    print('Post-test unique STM times', len({x['stm_t_ms'] for x in tel}),
          'ESP release to stopped samples', diag['write_to_zero_ms'], diag['write_to_pair_ms'])


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    extract()
    stopped()
