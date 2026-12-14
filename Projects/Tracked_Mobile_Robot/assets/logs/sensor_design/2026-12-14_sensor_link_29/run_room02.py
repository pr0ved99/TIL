"""Same Gazebo-only test and isolation as navigate.py, using the reviewed ROOM-02 geometry."""
import argparse
import os
import secrets
import subprocess
from pathlib import Path
import rclpy
import navigate as trial
from navigate import THIS, HERE, check_local, UDP
import room02

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['arrive','cancel'])
    parser.add_argument('seed',type=int)
    parser.add_argument('output',type=Path)
    parser.set_defaults(localization='amcl')
    args=parser.parse_args()
    check_local(os.environ)
    if not __debug__ or not all(os.getenv(k)==v for k,v in UDP.items()):
        raise RuntimeError('Use local_dds.py with an isolated ROS domain and assertions enabled')
    if subprocess.check_output(['ros2','node','list','--no-daemon','--spin-time','1.5']).strip():
        raise RuntimeError('Use an empty domain')
    subprocess.run(['sha256sum','--quiet','-c','inputs.sha256'],cwd=HERE,check=True)
    subprocess.run(['sha256sum','--quiet','-c','inputs.sha256'],cwd=THIS,check=True)
    subprocess.run(['sha256sum','--quiet','-c','room02.sha256'],cwd=THIS,check=True)
    room02.validate_world()
    args.output.mkdir()
    os.environ.update(GZ_PARTITION='tmr29_'+secrets.token_hex(10),GZ_IP='127.0.0.1')
    rclpy.init(args=[])
    node=rclpy.create_node('tmr27_trial',parameter_overrides=[rclpy.Parameter('use_sim_time',value=True)])
    try:
        # Adapt the trial in this process only. No prior map, target, or strip is used.
        trial.INPUT=room02.FOLDER
        trial.SOURCE=room02.ROOM
        trial.SOURCE_DIGEST=room02.REF_HASH
        trial.GRID=room02.GRID
        trial.DIGEST=room02.DIGEST
        trial.CELL=room02.CELL
        trial.ORIGIN=room02.ORIGIN
        trial.CENTER=room02.CENTER
        trial.START=room02.START
        trial.ROOM=room02.FOLDER/'cost.yaml'
        trial.BLOCK_ROWS=0
        trial.simulate(node,args,args.output)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
