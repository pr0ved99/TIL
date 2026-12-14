"""Generate ONLY the isolated room-center simulation from the frozen SENSOR-LINK-26 inputs."""
from pathlib import Path
import json
import math
import subprocess
import sys
import xml.etree.ElementTree as ET
import numpy as np
import yaml

HERE=Path(__file__).resolve().parent
S26=HERE.parent/'2026-12-14_sensor_link_26'
sys.path.insert(0,str(S26))
from scene import ROOT, START, ORIGINAL, GRID, ORIGIN, CELL, DIGEST, MODEL, BLOCK_ROWS, RADIUS, CONFIG
SIM=MODEL.parents[1]
XACRO=SIM.parent/'tmr_description/urdf/tmr.urdf.xacro'
CMD='/tmr27_sim/drive'
CENTER=json.loads((S26/'run01/center.json').read_text())
PROTOCOL=ROOT/'assets/logs/ros2/2026-11-23_tmr_nav03_evaluation/protocol.yaml'


def rectangles():
    """One row of identical spans at a time, with vertical coalescing."""
    active={}
    for j,row in enumerate([*(GRID!=254),np.zeros(GRID.shape[1],bool)]):
        spans=set(map(tuple,np.flatnonzero(np.diff(np.r_[False,row,False])).reshape(-1,2)))
        for pair in sorted(active.keys()-spans):
            yield (*pair,active.pop(pair),j)
        for pair in spans:
            active.setdefault(pair,j)


def world(folder):
    # The Gazebo plane and robot are from TMR. No rendering, localization or live sensors.
    tree=ET.parse(SIM/'worlds/drive.sdf')
    w=tree.find('world')
    w.find('physics/real_time_factor').text='0.7'
    for plugin in w.findall('plugin'):
        if plugin.get('name').endswith(('Sensors','Imu')):
            w.remove(plugin)
    urdf=subprocess.check_output(['xacro',str(XACRO),'gazebo_drive:=true'])
    robot=ET.fromstring(urdf)
    for part in robot.findall('gazebo'):
        for sensor in part.findall('sensor'):
            part.remove(sensor)
    urdf_path=folder/'model.urdf'
    ET.ElementTree(robot).write(urdf_path)
    model=ET.fromstring(subprocess.check_output(['gz','sdf','-p',str(urdf_path)])).find('model')
    assert model.get('name')=='tmr'
    ET.SubElement(model,'pose').text=f'{START[0]} {START[1]} 0.02 0 0 {math.radians(START[2])}'
    w.append(model)
    walls=ET.SubElement(w,'model',name='grid_exclusion')
    ET.SubElement(walls,'static').text='true'
    link=ET.SubElement(walls,'link',name='obstacles')
    covered=np.zeros_like(GRID)
    for i,(a,b,c,d) in enumerate(rectangles()):
        covered[c:d,a:b]+=1
        x,y=ORIGIN+CELL*np.array([a+b,c+d])/2
        col=ET.SubElement(link,'collision',name=f'block_{i}')
        ET.SubElement(col,'pose').text=f'{x} {y} 0.15 0 0 0'
        box=ET.SubElement(ET.SubElement(col,'geometry'),'box')
        ET.SubElement(box,'size').text=f'{CELL*(b-a)} {CELL*(d-c)} 0.30'
    assert np.array_equal(covered,GRID!=254)
    ET.indent(tree)
    tree.write(folder/'room.sdf',encoding='unicode')


def build(folder):
    folder.mkdir(exist_ok=True)
    assert CENTER['cell']==[38,68] and len(CENTER['poses'])==42 and CENTER['status']==4
    assert CENTER==json.loads((S26/'run02/center.json').read_text())
    assert (GRID[:BLOCK_ROWS]==0).all() and RADIUS==.23 and BLOCK_ROWS==20
    assert json.loads((S26/'metrics.json').read_text())['grid_sha256']==DIGEST
    world(folder)
    bridge=yaml.safe_load((SIM/'config/drive_bridge.yaml').read_text())
    bridge=[row for row in bridge if row['ros_topic_name'] in ['/cmd_vel','/tf','/odom','/clock']]
    for row in bridge:
        if row['ros_topic_name']=='/cmd_vel':
            row['ros_topic_name']=CMD
    assert [t['gz_topic_name'] for t in bridge if t['direction']=='ROS_TO_GZ']==['/model/tmr/cmd_vel']
    ctl=yaml.safe_load(MODEL.read_text())['controller_server']
    ctl['ros__parameters']['use_sim_time']=True
    ctl['ros__parameters']['FollowPath']['visualize']=False
    cm=yaml.safe_load(CONFIG.read_text())['global_costmap']['global_costmap']
    # MPPI's footprint critic requires a polygon. Circumscribe the entire planning disk.
    n=16
    r=RADIUS/math.cos(math.pi/n)+1e-5
    polygon=[[round(r*math.cos(a),7),round(r*math.sin(a),7)]
             for a in (2*math.pi*np.arange(n)/n)]
    cm['ros__parameters'].pop('robot_radius')
    cm['ros__parameters'].update(use_sim_time=True,footprint=json.dumps(polygon))
    for filename,obj in [('bridge.yaml',bridge),('control.yaml',dict(controller_server=ctl,local_costmap=dict(local_costmap=cm)))]:
        (folder/filename).write_text(yaml.safe_dump(obj,sort_keys=False))

    precise=yaml.safe_load((folder/'control.yaml').read_text())
    precise['controller_server']['ros__parameters']['general_goal_checker']['xy_goal_tolerance']=.05
    (folder/'precise.yaml').write_text(yaml.safe_dump(precise,sort_keys=False))

    smoother=yaml.safe_load(MODEL.read_text())['velocity_smoother']
    (folder/'smoother.yaml').write_text(yaml.safe_dump({'velocity_smoother':smoother},sort_keys=False))

if __name__=='__main__':
    build(Path(sys.argv[1]))
