"""Reconcile the three saved D attempts with USB, without controlling hardware."""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
sys.path.insert(0, str(HERE.with_name('2026-12-21_sensor_link_158')))
from ground119 import recover, require
from model import Proposal, update


def save(name, rows):
    with (HERE / name).open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def read_usb():
    boots = [[]]
    incomplete = []
    for line in (HERE / 'usb.txt').read_text().splitlines():
        m = re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)', line)
        if not m:
            # Retain the truncated line verbatim in usb.txt. Never interpolate it.
            require(' ENC,seq=2090,' in line and 'tim3=' not in line, 'unexpected USB damage')
            incomplete.append(2090)
            continue
        seq, t, left, right = map(int, m.groups()[1:])
        if seq == 1 and boots[-1]:
            boots.append([])
        if boots[-1]:
            prev = boots[-1][-1]
            skip = int(prev[1] == 2089 and incomplete == [2090])
            require(seq == prev[1] + 1 + skip and t > prev[2], 'USB continuity')
        boots[-1].append((m[1], seq, t, 32768-left, right-2147483648))
    require(len(boots) == 2 and incomplete == [2090], 'STM boot boundary')
    return boots[-1]


def movement_groups(samples):
    # Group count changes with at most 300 ms between changes. No command inference.
    blocks = []
    for prev, current in zip(samples, samples[1:]):
        if current[3:] == prev[3:]:
            continue
        if not blocks or current[2] - blocks[-1][2][2] > 300:
            blocks.append([prev, current, current])
        blocks[-1][2] = current
    return [dict(first_change=a[0], last_change=b[0], first_ms=a[2], last_ms=b[2],
                 delta_L=b[3]-p[3], delta_R=b[4]-p[4]) for p,a,b in blocks]


def audit(path, usb):
    log = json.loads(path.read_bytes())
    m, reports = recover(log)
    session = m['session']
    require((m['ui'], m['boot'], m['selection'], m['surface'], m['motion'],
             m['goal_L'], m['goal_R'], m['seconds'], m['limit'], m['launch']) ==
            (159, 2109258755, 1, 'air', 'D', 400, -400, 5, 2100, [90,-90]), 'profile')
    end = log['states'][-1][1]
    require(m['terminal'] == 'ABORTED' and log['result']['verified'] and
            m['final_zero_confirmed'] and m['reason'] == 'ground_skew' and
            m['sides'] == end['index'] == 1 and len(reports) == end['updates'], 'abort')
    tel = {}
    for _,x in log['telemetry']:
        require(x['encoder_valid'] and x['stm_connected'] and not x['stm_stale']
                and x['boot_id'] == m['boot'] and x['drop'] == 0, 'telemetry')
        tel[x['encoder_t_ms']] = x
    def powered(x):
        return x['left_pwm'] != 0 or x['right_pwm'] != 0
    def counts(x):
        return int(x['left_count']), int(x['right_count'])
    on = min(t for t,x in tel.items() if powered(x))
    off = min(t for t,x in tel.items() if t > on and not powered(x))
    stopped = min(t for t,x in tel.items() if t >= off and x['left_cps']==x['right_cps']==0)
    (l0,r0), = {counts(x) for t,x in tel.items() if t < on}
    for lo,hi,expected in [(min(tel), max(t for t in tel if t < on), (l0,r0)), (stopped, max(tel)+150, counts(tel[max(tel)]))]:
        observed = {s[3:] for s in usb if lo <= s[2] <= hi}
        require(observed == {expected}, f'USB vs telemetry at rest {lo}..{hi} {observed} {expected}')
    timeline = []
    positions = {}
    # first_ms is absent for the pre-PI abort. Never infer it from a later packet.
    pi = {m['first_ms']+r[0]:r for r in reports}
    integral = (0,0)
    for t,x in sorted(tel.items()):
        if t < on:
            continue
        lc,rc,lp,rp = (x[k] for k in ('left_cps','right_cps','left_pwm','right_pwm'))
        left,right = counts(x)
        l,r = left-l0, r0-right
        positions[t] = (l,r,l-r)
        if t < off:
            require(0 < lp <= 100 and -100 <= rp < 0 and l-r < 100, 'motion')
            if not pi or t < min(pi):
                require((lp,rp) == (90,-90), 'launch')
        else:
            require(not powered(x), 'restart')
        if t in pi:
            dt,applied,c1,c2,p1,p2 = pi[t]
            require(dt == applied and (lc,rc,lp,rp) == (c1,c2,p1,p2), 'report vs telemetry')
            require(x['encoder_arm_seq'] == m['arm'], 'arm')
            pwm, integral = update('D',integral,(l,r),(lc,rc),100,Proposal())
            require(pwm == (lp,rp), 'PI replay')
        timeline.append(dict(session=session, stm_encoder_ms=t,
            from_start_ms=t-m['first_ms'] if m['first_ms'] is not None else None,
            pi=int(t in pi), L_fwd=l, R_rev=r, L_lead=l-r,
            cps_L=lc, cps_R=rc, pwm_L=lp, pwm_R=rp, err=x['err']))
    require(sum(x['pi'] for x in timeline) == len(reports), 'PI coverage')
    require(all(b-a == 100 for a,b in zip(sorted(pi),sorted(pi)[1:])), 'PI interval')
    require(positions[off][2] >= 100 and max(positions[off][:2]) < 2100, 'skew vs distance')
    caps = [sum(abs(row[i]) == 100 for row in reports) for i in (4,5)]
    require(caps == [end['capL'],end['capR']], 'cap counts')
    return dict(session=session, reason=m['reason'], pi=len(reports), cap_L=caps[0], cap_R=caps[1],
                first_pi_lead=positions[min(pi)][2] if pi else None,
                last_pi_lead=positions[max(pi)][2] if pi else None,
                first_pwm_sample_ms=on, first_zero_pwm_ms=off, first_zero_both_ms=stopped,
                zero_L_fwd=positions[off][0], zero_R_rev=positions[off][1], zero_lead=positions[off][2],
                stop_L_fwd=positions[stopped][0], stop_R_rev=positions[stopped][1],
                err_start=tel[on]['err'], err_zero=tel[off]['err']), timeline


def main():
    for name in ('before.csv','after.csv'):
        with (HERE/name).open() as f:
            rows = list(csv.DictReader(f))
        require(len({r['tel_count'] for r in rows}) == len(rows) == 5 and
                all(r['reason']=='ESTOP_ACTIVE' and r['stm_stale']=='False' and
                    all(int(r[k])==0 for k in ('left_cps','right_cps','left_pwm','right_pwm'))
                    for r in rows), name)
    usb = read_usb()
    summary, timeline = [], []
    for path in sorted(HERE.glob('ground119*.json')):
        info, part = audit(path, usb)
        summary.append(info)
        timeline.extend(part)
    require([r['session'] for r in summary] == [1,2,5], 'saved D sessions')
    save('summary.csv', summary)
    save('timeline.csv', timeline)
    save('usb_motion.csv', movement_groups(usb))
    print('Verified',len(summary),'aborts and',sum(r['pi'] for r in summary),'reported PWM pairs.')


if __name__ == '__main__':
    main()
