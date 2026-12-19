"""Recompute split PI bench results from saved STM32 USB and ESP32 snapshots."""
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '03_Firmware/tests/duty_bench_candidate'))
from trace62 import decode


def read_jsonl(path):
    return [json.loads(line)[-1] for line in path.read_text().splitlines()]


def save(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def telemetry(path, reason):
    states = read_jsonl(path)
    assert len(states) == len({s['tel_count'] for s in states}) == 5
    for s in states:
        assert s['reason'] == reason and s['encoder_valid'] and not s['stm_stale']
        assert s['stm_connected'] and s['boot_id'] == 4128868457
        assert not any(s[k] for k in ('left_cps', 'right_cps', 'left_pwm', 'right_pwm', 'err', 'drop'))
    assert len({(s['encoder_arm_seq'], s['left_count'], s['right_count']) for s in states}) == 1
    return states[0]


def check_result(folder, trial, samples):
    goal = int(trial['right_goal'])
    records = read_jsonl(folder / trial['end_file'])
    state = telemetry(folder / ('telemetry_' + trial['telemetry'] + '.jsonl'), 'DISARM')
    for key in ('boot_id', 'encoder_arm_seq', 'left_count', 'right_count'):
        assert records[0][key] == state[key]
    # Both boot counter origins were verified before A. No wrap occurs here.
    _, _, _, l, r = samples[int(trial['first_seq']) + 54]
    assert (32768-l, r-2147483648) == (int(state['left_count']), int(state['right_count']))
    results = [s for s in records if s.get('phase') == 'PASS']
    if trial['pass_source'] == 'screen':
        assert not results and trial['name'] == 'A' and records[1]['phase'] == 'READY'
        screen = (folder / 'screen.txt').read_text().split('\n\n')[0]
        assert f"PI · 목표 좌 500 / 우 {goal} CPS / 보고 47회 · 10% 출력 좌 {trial['cap_L']}회 / 우 {trial['cap_R']}회" in screen
        assert '시험 완료 · 정지 확인' in screen and '2 / 2' in screen and '+90‰' in screen
        return None
    assert trial['pass_source'] == 'board' and results and all(s == results[0] for s in results)
    result = results[0]
    expected = dict(ctl=f'PI_R{goal}', goal=500, goalR=goal, proposed=90, index=2,
                    updates=47, capL=int(trial['cap_L']), capR=int(trial['cap_R']),
                    fresh=True, left=0, right=0, lc=0, rc=0, boot=state['boot_id'])
    assert all(result[k] == v for k, v in expected.items())
    info = decode(result['t62'])
    assert info['arm_seq'] == state['encoder_arm_seq']
    assert info['counts_equal'] and not info['invalid'] and not info['skipped']
    assert info['enc_stm'] < samples[int(trial['first_seq'])][2] < info['zero_stm']
    return info


def intervals(trial, samples):
    first = int(trial['first_seq'])
    rows = []
    for k in range(first-2, first+56):
        line, pc, t, l, r = samples[k]
        _, _, prev, pl, pr = samples[k-1]
        dt, dl, dr = t-prev, pl-l, r-pr
        offset = k-first
        assert dt in (100, 101)
        if offset < 0 or offset > 51:
            assert (dl, dr) == (0, 0)
        elif offset == 0:
            assert dl >= 0 and dr >= 0 and dl+dr > 0
        elif offset <= 50:
            assert dl > 0 and dr > 0
        rows.append(dict(name=trial['name'], seq=k, usb_line=line, pc=pc, t_ms=t,
                         elapsed_ms=t-samples[first][2], dt_ms=dt, delta_L=dl, delta_R=dr,
                         cps_L=round(1000*dl/dt, 4), cps_R=round(1000*dr/dt, 4),
                         analysis=int(20 < offset <= 45)))
    return rows


def summarize(trial, rows, start):
    first = int(trial['first_seq'])
    chosen = [s for s in rows if first+start < s['seq'] <= first+45]
    ms = sum(s['dt_ms'] for s in chosen)
    out = dict(name=trial['name'], goal_R=int(trial['right_goal']), start_seq=first+start,
               end_seq=first+45, duration_ms=ms, intervals=len(chosen))
    for side, goal in [('L', 500), ('R', out['goal_R'])]:
        counts = sum(s['delta_'+side] for s in chosen)
        cps = [s['cps_'+side] for s in chosen]
        out[side+'_counts'] = counts
        out[side+'_mean'] = round(1000*counts/ms, 4)
        out[side+'_low'], out[side+'_high'] = min(cps), max(cps)
        out[side+'_bias'] = round(1000*counts/ms-goal, 4)
        out[side+'_mae'] = round(sum(abs(v-goal) for v in cps)/len(cps), 4)
    out['left_faster'] = sum(s['delta_L'] > s['delta_R'] for s in chosen)
    return out


def main(folder):
    if not __debug__:
        raise RuntimeError('Assertions required')
    samples = {}
    for line, text in enumerate((folder/'stm_usb.txt').read_text().splitlines(), 1):
        m = re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)', text)
        if m:
            seq = int(m[2])
            assert seq not in samples
            samples[seq] = (line, m[1], *map(int, m.groups()[2:]))
    details, speeds, stops = [], [], {}
    for trial in csv.DictReader((folder/'trials.csv').read_text().splitlines()):
        stops[trial['name']] = check_result(folder, trial, samples)
        rows = intervals(trial, samples)
        details.extend(rows)
        speeds.extend(summarize(trial, rows, start) for start in (20, 25))
    if 'F' in stops:
        state = telemetry(folder / 'telemetry_030900.jsonl', 'ESTOP_ACTIVE')
        assert state['encoder_arm_seq'] == stops['F']['arm_seq']
        assert (state['left_count'], state['right_count']) == ('14865', '8804')
    save(folder/'intervals.csv', details)
    save(folder/'speeds.csv', speeds)
    (folder/'stop_time.json').write_text(json.dumps(stops, indent=2)+'\n')
    print(folder.name, {k: v and v['write_to_pair_ms'] for k, v in stops.items()})


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
