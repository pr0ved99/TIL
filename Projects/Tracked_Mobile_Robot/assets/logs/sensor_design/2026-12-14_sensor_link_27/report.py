"""A local-only timeline. Plots the values measured in Gazebo, with no ROS client."""
import json
import numpy as np
from verify import HERE, NAMES, PATH, GRID, ORIGIN, CELL, map_odom, read, verify


def build():
    data=read(HERE/'metrics.json')
    assert verify(HERE)==data
    data.update(path=PATH.round(6).tolist(),grid=GRID.tolist(),origin=ORIGIN.tolist(),cell=CELL)
    for name in NAMES:
        folder=HERE/name
        ev=read(folder/'run.json')['events']
        def series(source,cols):
            rows=np.asarray(read(folder/(source+'.json')))
            if source=='odom':
                rows=np.column_stack((map_odom(rows),rows[:,4:]))
            rows=rows[(rows[:,0]>=ev['send']-.05)&(rows[:,0]<=ev['result']+2.7)]
            rows[:,0]-=ev['send']
            return rows[:,cols].round(6).tolist()
        r=data['results'][name]
        r['world']=series('world',[0,1,2,3])
        r['odom']=series('odom',[0,1,2,3,4])
        r['cmd']=series('command',[0,1])
        if name.startswith('smooth'):
            r['raw']=series('raw_command',[0,1])
    template=(HERE/'viewer.html.in').read_text()
    (HERE/'replay.html').write_text(template.replace('/*LOG*/null',json.dumps(data,separators=(',',':'))))


if __name__=='__main__':
    build()
