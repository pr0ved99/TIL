"""Build a standalone ROOM-02 comparison from the actual replay and simulation logs."""
import sys
from pathlib import Path
import json
import numpy as np
HERE=Path(__file__).resolve().parent
SLIP=HERE.parent/'2026-12-14_room_02_slip'
sys.path.insert(0,str(HERE.parent/'2026-12-14_room_02_amcl'))
from view import grid,screen,MIRROR,BARRIER


def read(path):
    return json.loads(path.read_text())


def project(xy):
    return screen(np.array(xy)[...,:2])


def build():
    samples=np.genfromtxt(SLIP/'samples.csv',delimiter=',',names=True)
    slip=read(SLIP/'metrics.json')
    metrics=read(HERE/'room02_metrics.json')
    actual={}
    for key in ('slam',*slip):
        track=np.column_stack([samples[key+'_'+letter] for letter in ('x','y')])
        row=dict(path=project(track))
        if key!='slam':
            row.update(error=samples[key+'_cm'].round(3).tolist(),hit=slip[key]['overlap'])
        actual[key]=row
    sim={}
    for key,m in metrics.items():
        base=HERE/key
        events=read(base/'run.json')['events']
        path=np.asarray(read(base/'world.json'))
        subset=np.flatnonzero((path[:,0]>=events['send'])&(path[:,0]<events['result']+.6))
        sub=path[np.unique(np.r_[subset[::5],subset[-1]])]
        plans=read(base/'plans.json')
        sim[key]=dict(t=(sub[:,0]-events['send']).round(4).tolist(),path=project(sub[:,1:3]),metrics=m,
                      plans=[dict(t=round(x['at']-events['send'],4),path=project(x['poses'])) for x in plans])
    start=read(HERE/'new_inputs/start.json')
    data=dict(slips=actual,t=samples['time_s'].round(3).tolist(),sim=sim,grid=grid(),
              marks=[project(MIRROR),project(BARRIER)],goal=project(start['goal']),zero=project([0.,0.]))
    (HERE/'compare.html').write_text((HERE/'viewer.html.in').read_text().replace('__DATA__',
                                        json.dumps(data,separators=(',',':'),allow_nan=False)))

if __name__=='__main__':
    build()
