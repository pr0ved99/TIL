"""Offline assertions for the ROOM-02 archives, map server, planner and footprint."""
from zipfile import ZipFile
import json
import numpy as np
from rclpy.serialization import deserialize_message
from nav_msgs.msg import OccupancyGrid
from nav2_msgs.action import ComputePathToPose
from scene import CASES, GRID, DIGEST, HERE, ORIGIN, CELL, goal
from map_layers import RAW, SRC, ROOM, MARKS, world
import yaml

def read(path):
    return json.loads((HERE/path).read_text())

for title, folder in (('raw',SRC), ('review', ROOM.parent)):
    with ZipFile(HERE/f'room02_{title}.zip') as z:
        config=yaml.safe_load(z.read('room.yaml'))
        assert sorted(z.namelist())==sorted(['room.yaml', config['image']])
        for name in z.namelist():
            assert z.read(name)==(folder/name).read_bytes()
original=RAW[::-1]
assert np.all(original[GRID==254]==254)
for line in MARKS:
    for u,v in np.linspace(*line,100):
        x,y=np.floor((np.array(world(u,v))-ORIGIN)/CELL).astype(int)
        assert GRID[y,x]==0
topic=np.where(GRID==0,100,np.where(GRID==254,0,-1)).astype('i1')
for key in ['map','map_after']:
    grid=deserialize_message((HERE/'plan'/f'{key}.cdr').read_bytes(),OccupancyGrid)
    assert np.array_equal(np.asarray(grid.data).reshape(GRID.shape),topic)
assert read('plan/run.json')['grid_sha256']==DIGEST
for name,case in CASES.items():
    result=read('plan/'+name+'.json')
    res=deserialize_message((HERE/'plan'/f'{name}.cdr').read_bytes(),ComputePathToPose.Result)
    assert len(res.path.poses)==len(result['poses']) and res.error_code==result['error_code']
    assert np.allclose(result['goal'],goal(case)) and result['cell']==case['cell']
    x,y=case['cell']
    if name=='center':
        assert GRID[y,x]==254 and result['status']==4 and res.error_code==0
        assert result['check']=={'valid':True,'invalid':[]} and len(result['poses'])>1
        assert np.allclose(result['goal'][:2],result['poses'][-1][:2])
    else:
        assert GRID[y,x]==(205 if name.startswith('beyond') else 0)
        if name.startswith('beyond'):
            assert original[y,x]==254
        assert result['status']==6 and not res.path.poses and res.error_code==206
    print(name,'original',original[y,x],'now',GRID[y,x],'path points',len(res.path.poses))
print('Two archives, 200 line samples, both published grids and five Nav2 results checked.')
