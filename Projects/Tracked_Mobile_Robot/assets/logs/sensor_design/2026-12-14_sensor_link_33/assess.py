"""Split signed track observations by preceding motion and drive condition."""
from collections import Counter
from itertools import groupby
from statistics import median
import csv
import json
from sources import FILES, HERE, adjacent, collect

ZERO=(0,0)
# Windows are offline evidence rules for the 10 Hz archives, not MCU settings.
REST=4
SKIP_MS=500


def moving(row,side,sign):
    return sign*row.cps[side]>0


def quiet_length(prefix):
    """Require simultaneous zero output and zero speed. Check counts where available."""
    n=0
    for r in reversed(prefix):
        if r.pwm!=ZERO or r.cps!=ZERO or r.count!=prefix[-1].count:
            break
        n+=1
    return n


def entry(prefix,side,pwm,n=REST):
    if quiet_length(prefix)>=n:
        return 'rest'
    # Do not infer carry-over from one noisy sample or a direction change.
    last=prefix[-3:]
    if len(last)==3 and all(r.pwm[side]*pwm>0 and r.cps[side]*pwm>0 for r in last):
        if all(abs(r.pwm[side])>abs(pwm) for r in last):
            return 'reduced'
        return 'moving'
    return 'other'


def split(rows):
    """A missing TEL, clock gap or invalid encoder row ends the usable history."""
    cuts=[0]+[i for i in range(1,len(rows)) if not adjacent(rows[i-1],rows[i])]+[len(rows)]
    for start,end in zip(cuts,cuts[1:]):
        i=start
        for pwm,g in groupby(rows[start:end],key=lambda x:x.pwm):
            block=list(g)
            if pwm!=ZERO:
                yield rows[start:i],block
            i+=len(block)


def interval(rows,side):
    if not rows or rows[0].count is None:
        return None
    # Span between two actual count samples. Never multiply a zero sample by a period.
    span=0
    for _,group in groupby(rows,key=lambda r:r.count[side]):
        same=list(group)
        span=max(span,same[-1].enc_ms-same[0].enc_ms)
    return span


def assess(name,idx,prefix,block,side):
    r=block[0]
    l,q=r.pwm
    kind=('spin' if l*q<0 else 'curve' if min(abs(l),abs(q))==50 else
          'forward' if l>0 else 'reverse')
    pwm=r.pwm[side]
    assert pwm
    initial=entry(prefix,side,pwm)
    first=[x for x in block if x.ms-r.ms<=SKIP_MS]
    # A pair of nonzero CPS observations in the requested direction.
    response=any(moving(a,side,pwm) and moving(b,side,pwm) for a,b in zip(first,first[1:]))
    steady=[x for x in block if x.ms-r.ms>=SKIP_MS]
    directed=[moving(x,side,pwm) for x in steady]
    tail='short' if len(steady)<5 else 'continuous' if all(directed) else 'interrupted'
    return dict(run=name,surface=FILES[name][0],block=idx,start_ms=r.ms,end_ms=block[-1].ms,
                first_tel=r.seq,last_tel=block[-1].seq,kind=kind,side='LR'[side],pwm=pwm,
                other_pwm=r.pwm[1-side],entry=initial,quiet_n=quiet_length(prefix),
                initial_response=int(response) if response or block[-1].ms-r.ms>=SKIP_MS else None,
                steady=tail,steady_n=len(steady),zero_n=sum(x.cps[side]==0 for x in steady),
                opposite_n=sum(x.cps[side]*pwm<0 for x in steady),
                cps=median(x.cps[side] for x in steady) if steady else None,
                flat_count_ms=interval(block,side))


def summarize(rows):
    keys=('surface','kind','side','pwm','other_pwm','entry')
    def key(r):
        return tuple(r[k] for k in keys)
    for _,items in groupby(sorted(rows,key=key),key=key):
        items=list(items)
        usable=[r for r in items if r['steady']!='short']
        yield dict(**{k:items[0][k] for k in keys},episodes=len(items),
                   response=sum(r['initial_response']==1 for r in items),
                   no_response=sum(r['initial_response']==0 for r in items),
                   usable=len(usable),continuous=sum(r['steady']=='continuous' for r in usable),
                   median_cps=median(r['cps'] for r in usable) if usable else None,
                   runs=' '.join(sorted(set(r['run'] for r in items))))


def write_csv(name,rows):
    with (HERE/name).open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def run():
    captures,manifest=collect()
    traces,observations=[],[]
    for key,rows in captures.items():
        for idx,(prefix,block) in enumerate(split(rows),1):
            pair=[assess(key,idx,prefix,block,s) for s in (0,1)]
            observations.extend(pair)
            if key in ('G4','G5','lift15','floor15','turn20') or any(abs(r['pwm'])==50 for r in pair):
                traces.append(dict(run=key,block=idx,rows=pair,
                                   cps=[[r.ms-block[0].ms,*r.cps] for r in block]))
    groups=list(summarize(observations))
    sensitivity={}
    for n in (2,4,6):
        sel=[r for r in observations if r['quiet_n']>=n]
        sensitivity[n]=dict(blocks=len(sel)//2,low_tracks=sum(abs(r['pwm'])==50 for r in sel))
    summary=dict(files=len(manifest),tel=sum(d['unique'] for d in manifest),
                 repeated=sum(d['duplicates'] for d in manifest),
                 overlap=sum(d['overlap'] for d in manifest),blocks=len(observations)//2,
                 prior=Counter(r['entry'] for r in observations),
                 tail=Counter(r['steady'] for r in observations),
                 sensitivity=sensitivity)
    write_csv('runs.csv',manifest)
    write_csv('observations.csv',observations)
    write_csv('groups.csv',groups)
    for name,obj in [('summary',summary),('traces',traces)]:
        (HERE/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    run()
