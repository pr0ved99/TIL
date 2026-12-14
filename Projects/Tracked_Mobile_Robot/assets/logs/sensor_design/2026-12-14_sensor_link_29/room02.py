"""Use only ROOM-02 geometry for the new, independent Gazebo center test."""
from pathlib import Path
import json
import math
import numpy as np
import shutil
import sys
import xml.etree.ElementTree as ET
import yaml
from PIL import Image

HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'2026-12-14_room_02'
EXIST=HERE.parent/'2026-12-14_sensor_link_28/inputs'
FOLDER=HERE/'new_inputs'
sys.path.insert(0,str(SRC))
from map_layers import META, CELL, ROOM, corrected, grid_hash
sys.path.pop(0)
sys.path.insert(0,str(HERE.parent/'2026-12-14_sensor_link_26'))
from clearance import closest
sys.path.pop(0)
CENTER=json.loads((SRC/'plan/center.json').read_text())
REF=np.asarray(Image.open(ROOM.parent/'room.pgm'))
assert np.array_equal(REF,corrected()[0])
GRID=np.where(REF[::-1]==254,254,0).astype('u1')
ORIGIN=np.array(META['origin'][:2])
OBSTACLES=ORIGIN+(np.argwhere(GRID==0)[:,::-1]+.5)*CELL
DIGEST=grid_hash(GRID[::-1])
REF_HASH=grid_hash(REF)
RADIUS=.23


def distance(path):
    return float(closest(np.asarray(path)[:,:2],OBSTACLES,CELL)[0])


def start():
    path=np.array(CENTER['poses'])
    # Select the first centre point with 10 cm additional test clearance.
    index=next(i for i in range(len(path)-1) if distance(path[i:])>=RADIUS+.10)
    pick=[*path[index,:2],0.]
    return dict(original_m=distance([[0.,0.],[0.,0.]]),first_route_m=distance(path),
                extra_for_sim_m=.1,index=index,simulation_xy_deg=pick,
                new_start_m=distance([pick,pick]),goal=CENTER['goal'],cost_hash=DIGEST,
                reference_hash=REF_HASH)
START=start()['simulation_xy_deg']


def build():
    FOLDER.mkdir(exist_ok=True)
    (FOLDER/'start.json').write_text(json.dumps(start(),indent=2)+'\n')
    Image.fromarray(GRID[::-1]).save(FOLDER/'cost.pgm')
    (FOLDER/'cost.yaml').write_text(yaml.safe_dump(dict(META,image='cost.pgm')))
    doc=ET.parse(EXIST/'room.sdf')
    world=doc.find('world')
    world.find('model[@name="tmr"]/pose').text=f'{START[0]} {START[1]} 0.02 0 0 0'
    wall=world.find('model[@name="grid_exclusion"]/link')
    for child in list(wall):
        wall.remove(child)
    # The simulator collides with unknown cells, but they do not return laser points.
    for kind,mask in [('collision',GRID==0),('visual',REF[::-1]==0)]:
        for y,row in enumerate(mask):
            for a,b in np.flatnonzero(np.diff(np.r_[False,row,False])).reshape(-1,2):
                x0,y0=ORIGIN+CELL*np.array([(a+b)/2,y+.5])
                geom=ET.SubElement(wall,kind,name=f'{kind}_{y}_{a}')
                ET.SubElement(geom,'pose').text=f'{x0} {y0} .15 0 0 0'
                ET.SubElement(ET.SubElement(ET.SubElement(geom,'geometry'),'box'),'size').text=f'{(b-a)*CELL} {CELL} .30'
    ET.indent(doc)
    doc.write(FOLDER/'room.sdf',encoding='unicode')
    shutil.copyfile(EXIST/'bridge.yaml',FOLDER/'bridge.yaml')
    cfg=yaml.safe_load((EXIST/'amcl.yaml').read_text())
    cfg['amcl']['ros__parameters']['initial_pose']=dict(x=float(START[0]),y=float(START[1]),z=0.,yaw=0.)
    (FOLDER/'amcl.yaml').write_text(yaml.safe_dump(cfg,sort_keys=False))


def validate_world():
    assert json.loads((FOLDER/'start.json').read_text())==start()
    assert np.array_equal(np.asarray(Image.open(FOLDER/'cost.pgm'))[::-1],GRID)
    doc=ET.parse(FOLDER/'room.sdf')
    pose=np.fromstring(doc.findtext('.//model[@name="tmr"]/pose'),sep=' ')
    assert np.allclose(pose,[*START[:2],.02,0.,0.,0.])
    for kind,mask in [('collision',GRID==0),('visual',REF[::-1]==0)]:
        counts=np.zeros_like(GRID,dtype=int)
        for box in doc.findall(f'.//model[@name="grid_exclusion"]/link/{kind}'):
            p=np.fromstring(box.findtext("pose"),sep=' ')[:2]
            h=np.fromstring(box.findtext("geometry/box/size"),sep=' ')[:2]/2
            corners=(np.array([p-h,p+h])-ORIGIN)/CELL
            assert np.allclose(corners,np.round(corners))
            (a,b),(c,d)=np.round(corners).astype(int)
            counts[b:d,a:c]+=1
        assert np.array_equal(counts,mask)
    assert distance([START,START])>RADIUS+.10 and START[2]==0.
    assert grid_hash(REF)==json.loads((SRC/'layers.json').read_text())['grid_sha256']


if __name__=='__main__':
    build()
    validate_world()
    print(start())
