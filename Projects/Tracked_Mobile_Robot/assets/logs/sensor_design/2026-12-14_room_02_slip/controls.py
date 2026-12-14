"""Two held-out drives as negative controls and tests with known odometry perturbations."""
import json
from pathlib import Path
import numpy as np
from data import load
from scan_delta import SPAN,corrections

def run():
    results={}
    for name in ('room01','turn25'):
        t,o,scans=load(name)
        assert not corrections(t,o,scans,2).any()
        assert not corrections(t,o,scans,6).any()
        turns=np.abs(np.degrees(o[SPAN:,2]-o[:-SPAN,2]))
        eligible=np.flatnonzero((turns>=2)&(turns<=28))
        blocks=np.split(eligible,np.flatnonzero(np.diff(eligible)>1)+1)
        trials=[]
        for ids in blocks:
            if len(ids)<12:
                continue
            # Introduce 9 cm/s of *known* x error. Leave scans and yaw alone.
            a,b=ids[0],ids[-1]+SPAN
            delta=.09*(t[a:b+1]-t[a])
            for sign in (-1,1):
                bias=o[a:b+1].copy()
                bias[:,0]+=sign*delta
                translation=corrections(t[a:b+1],bias,scans[a:b+1],6)
                err=bias[-1,:2]+translation.sum(axis=0)-o[b,:2]
                trials.append(dict(first=int(a),last=int(b),sign=sign,
                        added_cm=round(float(delta[-1])*100,4),remaining_cm=round(float(np.linalg.norm(err))*100,4),
                        applied=int(np.count_nonzero(np.linalg.norm(translation,axis=1)))))
        improved=sum(r['remaining_cm']<r['added_cm'] for r in trials)
        results[name]=dict(scans=len(t),corrections_without_injection=0,
             eligible=len(eligible),segments=len(trials)//2,improved=improved,
             worsened=sum(r['remaining_cm']>r['added_cm'] for r in trials),
             unchanged=sum(r['remaining_cm']==r['added_cm'] for r in trials),
             trials=trials)
        print(name,len(t),len(eligible),len(trials),improved,results[name]['worsened'])
    return results

if __name__=='__main__':
    Path(__file__).with_name('controls.json').write_text(json.dumps(run(),indent=2)+'\n')
