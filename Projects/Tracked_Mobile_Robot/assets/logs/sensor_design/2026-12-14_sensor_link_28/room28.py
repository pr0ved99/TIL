"""Use the 27 physics world unchanged, and render only the original occupied cells to the 10 Hz lidar."""
import json
import subprocess
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import yaml

HERE=Path(__file__).resolve().parent
S27=HERE.parent/'2026-12-14_sensor_link_27'
S25=HERE.parent/'2026-12-14_sensor_link_25'
sys.path.insert(0,str(S27))
from prepare import XACRO, SIM, ORIGIN, CELL, ORIGINAL, START
from overlay import SOURCE
from scene import SOURCE_DIGEST
INPUT=HERE/'inputs'


def build(dest):
    dest.mkdir(exist_ok=True)
    tree=ET.parse(S27/'inputs/room.sdf')
    w=tree.find('world')
    plugin=ET.parse(SIM/'worlds/drive.sdf').find('.//plugin[@filename="gz-sim-sensors-system"]')
    w.insert(5,plugin)
    urdf=subprocess.check_output(['xacro',str(XACRO),'gazebo_drive:=true'])
    robot=ET.fromstring(urdf)
    for item in robot.findall('gazebo'):
        for sensor in item.findall('sensor'):
            if sensor.get('type')!='gpu_lidar':
                item.remove(sensor)
    filename=dest/'laser.urdf'
    ET.ElementTree(robot).write(filename)
    converted=subprocess.check_output(['gz','sdf','-p',str(filename)])
    lidar=ET.fromstring(converted).find('.//link[@name="base_footprint"]/sensor[@type="gpu_lidar"]')
    assert lidar.findtext('gz_frame_id')=='laser_frame' and float(lidar.findtext('update_rate'))==10
    w.find('model[@name="tmr"]/link[@name="base_footprint"]').append(lidar)
    # Unknown space and the assumed no-go strip remain in collision geometry only.
    wall=w.find('model[@name="grid_exclusion"]/link')
    for y,row in enumerate(ORIGINAL==0):
        for a,b in np.flatnonzero(np.diff(np.r_[False,row,False])).reshape(-1,2):
            x0,y0=ORIGIN+CELL*np.array([(a+b)/2,y+.5])
            vis=ET.SubElement(wall,'visual',name=f'wall_{y}_{a}')
            ET.SubElement(vis,'pose').text=f'{x0} {y0} 0.15 0 0 0'
            ET.SubElement(ET.SubElement(ET.SubElement(vis,'geometry'),'box'),'size').text=f'{(b-a)*CELL} {CELL} 0.30'
    ET.indent(tree)
    tree.write(dest/'room.sdf',encoding='unicode')
    bridge=yaml.safe_load((S27/'inputs/bridge.yaml').read_text())
    scan=next(v for v in yaml.safe_load((SIM/'config/drive_bridge.yaml').read_text()) if v['ros_topic_name']=='/scan')
    assert scan['direction']=='GZ_TO_ROS'
    (dest/'bridge.yaml').write_text(yaml.safe_dump(bridge+[scan],sort_keys=False))
    amcl=yaml.safe_load((S25/'localization.yaml').read_text())
    params=amcl['amcl']['ros__parameters']
    params.update(use_sim_time=True,scan_topic='/scan',laser_max_range=8.0,set_initial_pose=True,
                  initial_pose=dict(zip(('x','y','z','yaw'),[*START[:2],0.,float(np.deg2rad(START[2]))])))
    (dest/'amcl.yaml').write_text(yaml.safe_dump(amcl,sort_keys=False))

if __name__=='__main__':
    build(Path(sys.argv[1]) if len(sys.argv)>1 else INPUT)
