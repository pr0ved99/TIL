"""Offline cross-check of browser trial snapshots and an independent status stream."""
import gzip
import json
from itertools import groupby
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parent


def records(name):
    path = ROOT / (name + '.jsonl')
    stream = path.open() if path.exists() else gzip.open(str(path)+'.gz', 'rt')
    with stream:
        for line in stream:
            if line.endswith('\n'):
                yield json.loads(line)


def identical(sample, status):
    if not status:
        return False
    return (
        status['boot_id'] == sample['boot']
        and status['encoder_arm_valid'] and status['encoder_valid']
        and not status['stm_stale'] and status['stm_connected']
        and status['state'] == 'ARMED' and status['w_mradps'] == 0
        and all(sample[k] == status[v] for k, v in (
            ('t', 'stm_t_ms'), ('enc', 'encoder_t_ms'), ('arm', 'encoder_arm_seq'),
            ('tel', 'tel_count'), ('seq', 'last_seq'), ('drop', 'drop'),
            ('err', 'err'), ('v', 'vx_mmps')))
        and all(sample[k] == [status['left_'+v], status['right_'+v]]
                for k, v in [('pwm', 'pwm'), ('cps', 'cps'), ('counts', 'count')]))


def motor(rows, sign, i):
    if not rows:
        return None
    early = [s for s in rows if s['t'] - rows[0]['t'] <= 500]
    tail = [s for s in rows if s['t'] - rows[0]['t'] >= 500]
    cps = [s['cps'][i] for s in tail]
    directed = [x * sign > 0 for x in cps]
    runs = [list(group) for zero, group in groupby(rows, key=lambda s: s['cps'][i] == 0)
            if zero]
    longest = max(runs, key=len, default=[])
    return dict(pwm_permille=rows[0]['pwm'][i],
                longest_zero_cps_run=len(longest),
                zero_run_first_tel=longest[0]['tel'] if longest else None,
                zero_run_last_tel=longest[-1]['tel'] if longest else None,
                zero_run_count_fixed=len({s['counts'][i] for s in longest})==1 if longest else None,
                initial_pair=any(a['cps'][i]*sign > 0 and b['cps'][i]*sign > 0
                                 for a, b in zip(early, early[1:])),
                tail_n=len(tail), tail_median_cps=median(cps) if cps else None,
                tail_zeros=cps.count(0), tail_forward=sum(directed),
                tail_count_change=int(tail[-1]['counts'][i])-int(tail[0]['counts'][i]) if tail else None,
                steady=('short' if len(tail)<5 else 'continuous' if all(directed) else 'interrupted'))


def consecutive(rows):
    return bool(rows) and all(
        b['tel']==a['tel']+1 and 85<=b['t']-a['t']<=115 and
        80<=b['enc']-a['enc']<=120 and a['arm']==b['arm'] and
        a['drop']==b['drop'] and a['err']==b['err']
        for a,b in zip(rows,rows[1:]))


def trial(a, by_id, acks, wire):
    sign = a['sign']
    rows = a['samples']
    target = [s for s in rows if s['v'] == sign * a['level']]
    high = [s for s in rows if s['v'] == sign * 100]
    sent = [x['text'] for x in a['sent']]
    commands = [(msg.split(',')[0], int(msg.split('request_id=')[1].split(',')[0]))
                for msg in sent if 'request_id=' in msg]
    inputs = [wire[req] for cmd,req in commands if cmd=='CMD']
    results = [acks.get((a['session'],req),{}) for cmd,req in commands]
    zero = a.get('zeroAck')
    if zero:
        ack = acks.get((a['session'],zero['id']),{})
        cmd = wire[zero['id']]
        zero_ok = (cmd['cmd']==ack.get('cmd')=='CMD' and cmd['vx_mmps']==cmd['w_mradps']==0
                   and ack.get('seq')==zero['seq'] and ack.get('status')=='OK')
    stops = [acks[(a['session'],req)] for cmd,req in commands
             if cmd=='DISARM' and (a['session'],req) in acks]
    end = stops[-1] if stops else None
    after = []
    if rows:
        last = rows[-1]['tel']
        for i in range(last+1, last+17):
            s = by_id.get((a['boot'], i))
            if not s or s['state']=='ARMED' and s['encoder_arm_seq']!=rows[-1]['arm']:
                break
            after.append(s)
    off = [s for s in after if s['state']=='DISARMED' and end
           and s['last_seq']==end['seq'] and not s['left_pwm'] and not s['right_pwm']]
    quiet = [s for s in off if s['left_cps']==s['right_cps']==0]
    quiet_four = any(
        g[-1]['tel_count']-g[0]['tel_count']==3
        and len({(s['left_count'],s['right_count']) for s in g})==1
        and all(s['encoder_valid'] and s['stm_connected'] and not s['stm_stale'] for s in g)
        for i in range(len(quiet)-3) for g in [quiet[i:i+4]])
    matched = sum(identical(x,by_id.get((x['boot'],x['tel']))) for x in rows)
    events = {event['stage']:event['ms'] for event in a['events']}
    rest = [r for r in rows if r['stage']=='REST'][-4:]
    rest_ok = (len(rest)==4 and consecutive(rest)
               and all(r['v']==0 and r['pwm']==r['cps']==[0,0]
                       and r['counts']==rest[0]['counts'] for r in rest))
    return dict(mode=a['mode'], request_mmps=sign*a['level'],
                arm_seq=rows[0]['arm'] if rows else None, rest_samples=a['rest'],
                four_rest_confirmed=rest_ok, continuous_tel=consecutive(rows),
                sent_vx_mmps=[v for v, group in groupby(s['vx_mmps'] for s in inputs)],
                cancelled_ids=[s['request_id'] for s in results if s.get('status')=='CANCELLED'],
                missing_results=sum(not s for s in results),
                tel_first=rows[0]['tel'] if rows else None,
                tel_last=rows[-1]['tel'] if rows else None,
                samples=len(rows), matched=matched, reason=a['events'][-1]['why'],
                zero_ack=a.get('zeroAck',{}).get('seq'),
                zero_ack_ok=zero_ok if zero else None,
                release_to_ack_ms=round(zero['ms']-events['RELEASE'],1) if zero else None,
                disarm_seq=end['seq'] if end else None,
                disarm_ok=bool(end and end['status']=='OK'),
                disarm_tel=off[0]['tel_count'] if off else None,
                four_quiet_after_disarm=quiet_four,
                confirmed_disarmed=bool(off), zero_cps_reports=len(quiet),
                control_duration_ms=round(events.get('RELEASE',events['END']) -
                    events.get('HIGH',events.get('LOW',events['END'])),1),
                high_samples=len(high), target_samples=len(target),
                left=motor(target,sign,0), right=motor(target,sign,1))


def analyze():
    direct = [r['status'] for r in records('direct') if 'status' in r]
    by_id = {(s['boot_id'],s['tel_count']):s for s in direct}
    by_time = {(s['boot_id'],s['uptime_ms']):s for s in direct}
    acks, attempts, wire = {}, {}, {}
    same = different = 0
    for r in records('ui'):
        if r['type']=='command_result':
            acks[(r['session_id'],r['request_id'])] = r
        elif r['type']=='sent' and 'request_id' in r:
            wire[r['request_id']] = r
        elif r['type']=='trial':
            a = r['trial']
            attempts[(a['boot'],a['session'],a['started'])] = a
        elif r['type']=='report':
            s = r['status']
            other = by_time.get((s['boot_id'],s['uptime_ms']))
            if other is not None:
                same += other == s
                different += other != s
    trials = [trial(a, by_id, acks, wire) for a in attempts.values()]
    captured = {(x['boot'],x['tel']) for a in attempts.values() for x in a['samples']}
    powered = {k for k,s in by_id.items() if s['left_pwm'] or s['right_pwm']}
    extra = [dict(tel=k[1], arm=by_id[k]['encoder_arm_seq'], vx=by_id[k]['vx_mmps'])
             for k in sorted(powered-captured)]
    return dict(common_equal=same, common_different=different, direct_reports=len(direct),
                direct_nonzero_tel=len(powered), powered_outside_snapshots=extra,
                trials=trials)


if __name__=='__main__':
    print(json.dumps(analyze(),indent=2))
