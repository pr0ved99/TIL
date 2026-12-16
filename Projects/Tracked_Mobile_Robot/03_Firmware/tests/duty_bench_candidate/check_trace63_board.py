"""Reconcile the saved SENSOR-LINK 63 release, telemetry and Chrome log offline."""
import csv
from datetime import datetime
import gzip
from itertools import groupby
import json
from pathlib import Path
import sys

from observe_trial import TrialEnd, current_telemetry
from trace62 import check_pair, read, summarize

LOG = Path(__file__).resolve().parents[3] / 'assets/logs/sensor_design/2026-12-16_sensor_link_63'


def check_browser(result, states):
    stamps, lines = zip(*(line.split(' ms  ', 1) for line in
                          (LOG / 'operator.txt').read_text(encoding='utf8').splitlines()))
    stamps = list(map(int, stamps))
    assert stamps == sorted(stamps)
    session = f"boot={result['boot']} session={result['owner']}"
    # The user's extract starts at RUNNING. It has no first request or ACK.
    sent = [f'TX HOLD q={q} sel=1' for q in range(2, 9)] + ['TX RELEASE q=9 sel=1']
    replies = [f'ACK q={q} accepted=true pass=0 abort=0 {session}' for q in range(2, 10)]
    assert [s for s in lines if s.startswith('TX ')] == sent
    assert [s for s in lines if s.startswith('ACK ')] == replies
    assert all(lines.index(tx) < lines.index(rx) for tx, rx in zip(sent, replies))
    for phase in ('RUNNING', 'STOPPING', 'ABORTED'):
        first = next(s for s in states if s['phase'] == phase)
        assert first['fresh']
        entry, = (s for s in lines if s.startswith(phase + ' '))
        assert entry == (
            f"{phase} sel={first['sel']} target={first['target']} index={first['index']} "
            f"level={first['level']} fresh=true PWM={first['left']}/{first['right']} "
            f"CPS={first['lc']}/{first['rc']} {first['reason']} owner={first['owner']} {session}")
    screen = (LOG / 'screen.txt').read_text(encoding='utf8').splitlines()
    assert lines[-1] == ' · '.join(screen[:2]) == '중단 · 정지 확인 · W 키 해제 · 출력 0 확인'
    assert screen[3:12:2] == ['1 / 2', '+100‰', '—', '0 / 0', '0‰ / 0‰']
    assert lines[-6:-3] == (sent[-1], replies[-2], replies[-1])
    elapsed = [t - stamps[-6] for t in stamps[-5:]]
    assert elapsed == [12, 62, 62, 392, 392]
    print('Chrome ms from RELEASE q=9 to ACK 8, ACK 9, STOPPING, ABORTED, UI log:', elapsed)


def check_samples(rows, result):
    p = result['timing']
    start = next(t for _, t, r in rows if r.get('phase') == 'RUNNING')
    reports = {}
    for stamp, t, r in rows:
        if t < start or r.get('source') != 'STM_UART':
            continue
        assert current_telemetry(r) and r['boot_id'] == result['boot'] and r['err'] == r['drop'] == 0
        tick = r['stm_t_ms']
        elapsed = r['uptime_ms'] - r['stm_age_ms'] - p['write_esp']
        fields = ('tel_count', 'encoder_t_ms', 'last_seq', 'state', 'reason', 'left_pwm',
                  'right_pwm', 'left_count', 'right_count', 'left_cps', 'right_cps')
        row = dict(stm_ms=tick, esp_from_write_ms=elapsed, **{k: r[k] for k in fields})
        assert reports.setdefault(tick, row) == row
    assert list(reports) == list(range(124100, 194701, 100))
    assert [r['tel_count'] for r in reports.values()] == list(range(4027, 4734))
    assert not p['invalid'] and not p['skipped'] and p['sample_age_ms'] == 4
    assert reports[p['tel_stm']]['last_seq'] == p['arm_seq']
    for key in ('tel', 'off', 'zero', 'second'):
        assert reports[p[key+'_stm']]['esp_from_write_ms'] == p[key+'_esp'] - p['write_esp']
    assert [t for t, r in reports.items() if r['left_pwm']] == [124700, 124800]
    assert all(r['right_pwm'] == 0 for r in reports.values())
    for t, r in reports.items():
        if t < 190200:
            assert int(r['right_count']) == r['right_cps'] == 0
            if t >= p['off_stm']:
                assert r['state'] == 'DISARMED' and r['last_seq'] == p['arm_seq'] + 4094
            if t >= p['zero_stm']:
                assert r['left_count'] == '122' and r['left_cps'] == 0
        else:
            assert r['reason'] == 'ESTOP_ACTIVE'
    window = [r for t,r in reports.items() if 124700 <= t <= 125300]
    assert [(r['left_pwm'], int(r['left_count']), r['left_cps']) for r in window] == [
        (100, 13, 0), (100, 64, 320), (0, 118, 560), (0, 122, 340),
        (0, 122, 0), (0, 122, 0), (0, 122, 0)]
    times = [p['write_to_'+k+'_ms'] for k in ('ack','off','zero','pair','end')]
    assert times == [20, 64, 263, 363, 363]
    print('ESP ms from DISARM write attempt to ACK, PWM zero, zero CPS, pair, verdict:', times)
    print('STM reports 4027..4733 consecutive:', len(reports), 'pair 4037/4038 counts 122/0')
    return window


def check():
    path = LOG / 'observer.jsonl.gz'
    result = read(path, check_tel=True)
    assert result == json.loads((LOG / 'decoded.json').read_text())
    assert [result[k] for k in ('phase','reason','target','index','level')] == ['ABORTED','released',1,1,100]
    with gzip.open(path, 'rt', encoding='utf8') as f:
        rows = list(map(json.loads, f))
    states = [r for _,_,r in rows if r.get('kind') == 'pv_state']
    assert [k for k,_ in groupby(r['phase'] for r in states)] == [
        'WAIT', 'READY', 'RUNNING', 'STOPPING', 'ABORTED']
    check_browser(result, states)
    window = check_samples(rows, result)
    relock = [json.loads(line)[1] for line in (LOG / 'relock.jsonl').read_text().splitlines()]
    assert len(relock) == len({x['tel_count'] for x in relock}) == 5
    assert all(current_telemetry(x) and x['boot_id'] == result['boot'] and x['tel_count'] > 4733
               and x['reason'] == 'ESTOP_ACTIVE' and (x['left_count'],x['right_count']) == ('121','-1')
               and not any(x[k] for k in ('left_pwm','right_pwm','left_cps','right_cps','err','drop'))
               for x in relock)
    terminal = next(s for s,_,r in rows if r.get('phase') == 'ABORTED')
    end = TrialEnd()
    # Check that the single-trial recorder would retain the complete proof.
    stop = next(i for i, (_, t, r) in enumerate(rows) if end(t, r))
    prefix = rows[:stop + 1]
    close = prefix[-1][0]
    assert summarize(prefix, require_t62=True) == result
    check_pair((r for _, _, r in prefix), result['boot'], result['timing'])
    duration = datetime.fromisoformat(rows[-1][0]) - datetime.fromisoformat(terminal)
    print('Last observer row after ABORTED (s):', duration.total_seconds(), 'USB-only power, HTTP recheck: 5/5')
    print('Offline TrialEnd replay would close at', close, 'with matching t62 and STM pair')
    return window


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without -O to enable evidence checks.')
    data = check()
    if len(sys.argv) == 2:
        with Path(sys.argv[1]).open('x', newline='', encoding='utf8') as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
