"""Offline reader for lifted motor trials. Never connects to a board."""
import argparse
import csv
import json
import re
from pathlib import Path
from statistics import mean, pstdev

from ground119 import profiles, require, uint

MASK = 2**32 - 1
FIELDS = ('leg', 'direction', 'ms', 'tick', 'enc', 'count_L', 'count_R',
          'cps_L', 'cps_R', 'pwm_L', 'pwm_R')


def profile(tag):
    """Decode the v150 wire contract, including its check digits."""
    require(isinstance(tag, str) and re.fullmatch(r'MX[UP][BLR][FRC][0-9]{9}', tag), 'air tag')
    require(sum((i+1)*ord(c) for i,c in enumerate(tag[:12])) % 97 == int(tag[-2:]), 'check digits')
    side, pattern = 'BLR'.index(tag[3]), tag[4]
    pi = tag[2] == 'P'
    v, run, rest, cycles = int(tag[5:8]), int(tag[8:10]), int(tag[10]), int(tag[11])
    require(v in profiles()[0] if pi else 50 <= v <= 120, 'target')
    require(5 <= run <= 60, 'run duration')
    if pattern == 'C':
        require(rest >= 3 and cycles and 2*(run+rest)*cycles <= 60, 'cycle duration')
        directions = [1,-1]*cycles
    else:
        require(rest == 0 and cycles == 1, 'unexpected repeat')
        directions = [-1 if pattern == 'R' else 1]
    return dict(side=side, pi=pi, value=v, run=run, rest=rest, signs=directions,
                motion='S' if pattern == 'R' else 'W', seconds=len(directions)*(run+rest),
                goal=v if pi else 0, limit=run*v+100 if pi else run*1000)


def recover(log):
    """Return the recorded verdict and unique on-leg STM snapshots.

    Phase changes can arrive before the first corresponding TEL. Do not
    attribute a queued sample to the following leg or invent a zero point.
    """
    require(log['version']==150 and log['ui'] in (150,159,169,176) and log['surface']=='air', 'air format')
    p = profile(log['air'])
    require(all(log[k]==p[k] for k in ('seconds','goal','limit','motion')), 'metadata')
    require(log['overflow'] is False and 0 < len(log['states']) <= 4096, 'missing states or overflow')
    result = log['result']
    phase = result['phase']
    require(phase in ('PASS','ABORTED','UNCONFIRMED') and
            result['verified'] is (phase!='UNCONFIRMED'), 'verdict')
    require(all(uint(log[k]) and log[k] for k in ('boot','session','sel')), 'identity')
    first = 90 if p['pi'] else p['value']
    last, index, edge, prev_tick, arm = -1, 0, None, None, None
    rows = []
    for stamp,x in log['states']:
        require(type(stamp) is int and stamp >= last and x['kind']=='pv_state', 'order')
        last = stamp
        if not index and x['phase']=='READY' and not x['sel'] and not x['owner']:
            continue
        require(all(x[k]==log[k] for k in ('boot','session','sel','air','motion')) and
                x['owner']==log['session'] and x['target']==p['side'], 'trial changed')
        require(all(uint(x[k]) for k in ('edge','tick','index','arm','enc')), 'time or index')
        require(all(type(x[k]) is int for k in ('left','right','lc','rc','level')), 'sample')
        i = x['index']
        require(index<=i<=index+1 and i<=2*len(p['signs']), 'missing transition')
        if i!=index:
            if index:
                interval = (p['run'] if index%2 else p['rest'])*1000
                require(interval<=((x['edge']-edge)&MASK)<=interval+20, 'interval')
            edge, index = x['edge'], i
        if not i:
            continue
        require(edge==x['edge'], 'edge changed')
        leg = (i+1)//2
        sign = p['signs'][leg-1]
        require(x['level']==(first*sign if i%2 else 0), 'wrong direction')
        if x['tick']==prev_tick:
            continue
        if prev_tick is not None:
            require(0<((x['tick']-prev_tick)&MASK)<2**31, 'STM time reversed')
        prev_tick = x['tick']
        elapsed = (x['tick']-edge)&MASK
        if not i%2 or elapsed>=p['run']*1000 or x['phase']!='RUNNING':
            continue
        require(x['fresh'] is True and x['arm'] and ((x['tick']-x['enc'])&MASK)<=20, 'stale sample')
        if arm is None:
            arm=x['arm']
        require(arm==x['arm'], 'ARM changed')
        require(len(x['counts'])==2 and all(isinstance(n,str) and re.fullmatch(r'-?[0-9]+',n)
                                              for n in x['counts']), 'counts')
        for side,(pm,cps) in enumerate(((x['left'],x['lc']),(x['right'],x['rc'])),1):
            if p['side'] in (0,side):
                require(0 < sign*pm <= 100 if p['pi'] else sign*pm==first, 'unexpected output')
                require(0 <= sign*cps < 1000, 'unexpected speed')
            else:
                require(pm==cps==0, 'inactive track')
        rows.append((leg,sign,elapsed,x['tick'],x['enc'],*map(int,x['counts']),
                     x['lc'],x['rc'],x['left'],x['right']))
    if phase!='UNCONFIRMED':
        require(x['phase']==phase and x['fresh'] is True and
                not any(x[k] for k in ('left','right','lc','rc')), 'terminal stop')
    if phase=='PASS':
        require(index==2*len(p['signs']) and not x['reason'] and
                x['proposed']==first*p['signs'][0], 'incomplete trial')
        if p['rest']:
            require(((x['tick']-edge)&MASK)>=p['rest']*1000, 'short final pause')
        for leg in range(1, len(p['signs'])+1):
            at = [r[2] for r in rows if r[0]==leg]
            require(at and at[0]<=250 and at[-1]>=p['run']*1000-250 and
                    all(b-a<=250 for a,b in zip(at,at[1:])), 'incomplete leg telemetry')
    return dict(**p,terminal=phase,reason=x.get('reason','')),rows


def summarize(meta,rows):
    """Use positive speeds for direction comparisons. CSV retains the signs."""
    out=[]
    for leg,sign in enumerate(meta['signs'],1):
        segment=[r for r in rows if r[0]==leg]
        if not segment:
            continue
        for side in (1,2):
            if meta['side'] not in (0,side):
                continue
            steady=[r for r in segment if r[2]>=1000]
            def speed(samples):
                return round(mean(sign*r[6+side] for r in samples),2) if samples else None
            out.append(dict(leg=leg, direction='F' if sign==1 else 'R', track='LR'[side-1],
                samples=len(segment), last_ms=segment[-1][2],
                first_motion_ms=next((r[2] for r in segment if r[6+side]),None),
                mean_after_1s=speed(steady),
                sd_after_1s=round(pstdev(r[6+side] for r in steady),2) if steady else None,
                early_cps=speed([r for r in steady if r[2]<3000]),
                late_cps=speed([r for r in segment if r[2]>=meta['run']*1000-2000]),
                mean_pm=round(mean(abs(r[8+side]) for r in steady),2) if steady else None))
    return out


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log',type=Path)
    cli.add_argument('--csv',type=Path)
    args=cli.parse_args()
    try:
        meta,rows=recover(json.loads(args.log.read_text(encoding='utf-8')))
        print(json.dumps(dict(meta=meta,segments=summarize(meta,rows)),indent=2))
        if args.csv:
            with args.csv.open('x', encoding='utf-8', newline='') as fp:
                writer=csv.writer(fp)
                writer.writerow(FIELDS)
                writer.writerows(rows)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError) as exc:
        cli.error(str(exc))


if __name__=='__main__':
    main()
