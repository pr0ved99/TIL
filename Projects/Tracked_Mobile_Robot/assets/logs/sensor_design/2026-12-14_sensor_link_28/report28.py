"""Show time-matched Gazebo trajectories; never send a command."""
from audit28 import HERE,NAMES,PATH,XY,read,trace,compare
import json
import numpy as np

def render():
    data=read(HERE/'metrics.json')
    assert compare(HERE)==data
    data['path']=PATH.round(5).tolist()
    data['goal']=XY.tolist()
    for name in NAMES:
        run,t,truth,wheel,estimated,scans,poses=trace(HERE/name)
        data['trials'][name]['samples']=np.column_stack([t,truth,estimated]).round(5).tolist()
    output=(HERE/'compare.html.in').read_text().replace('/*MEASURED*/null',json.dumps(data,separators=(',',':')))
    (HERE/'compare.html').write_text(output)

if __name__=='__main__':
    render()
