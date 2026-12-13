"""Reload the recorded map in an isolated Nav2 server and compare every cell."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from lifecycle_msgs.msg import Transition
from lifecycle_msgs.srv import ChangeState
from nav_msgs.msg import OccupancyGrid
import numpy as np
import rclpy
from rclpy.qos import QoSProfile,DurabilityPolicy
import yaml

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"2026-12-14_sensor_link_18"))
from map_replay import background, spin
from local_dds import UDP, check_local


def verify(folder,log):
    state=json.loads((folder/"status.json").read_text())
    config=yaml.safe_load((folder/"room.yaml").read_text())
    old=state["grid"]
    assert old["image"]==config["image"]
    node=rclpy.create_node("verify_tmr_grid")
    maps=[]
    qos=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL)
    node.create_subscription(OccupancyGrid,"/map",maps.append,qos)
    with background(["ros2","run","nav2_map_server","map_server","--ros-args","-p",
                     "yaml_filename:="+str(folder/"room.yaml")],log) as proc:
        client=node.create_client(ChangeState,"/map_server/change_state")
        assert client.wait_for_service(timeout_sec=8),log.read_text()[-450:]
        for step in (Transition.TRANSITION_CONFIGURE,Transition.TRANSITION_ACTIVATE):
            req=ChangeState.Request()
            req.transition.id=step
            task=client.call_async(req)
            rclpy.spin_until_future_complete(node,task,timeout_sec=8)
            assert task.done() and task.result().success,log.read_text()[-400:]
        spin(node,6,lambda:bool(maps))
        assert maps and proc.poll() is None
    node.destroy_node()
    m=maps[-1]
    assert m.header.frame_id=="map"
    assert m.info.width==old["width"] and m.info.height==old["height"]
    assert abs(m.info.resolution-config["resolution"])<1e-6
    a=m.info.origin.position
    assert np.allclose([a.x,a.y],config["origin"][:2])
    grid=np.asarray(m.data,dtype=np.int8)
    assert hashlib.sha256(grid.tobytes()).hexdigest()==old["grid_sha256"]
    print(json.dumps(dict(reloaded_cells=grid.size,resolution_m=config["resolution"],
                          **old,halt=state["halt"]),indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    check_local(os.environ)
    if any(os.getenv(k)!=v for k,v in UDP.items()) or subprocess.check_output(["ros2","node","list","--no-daemon"]).strip():
        parser.error("Run local_dds.py with a separate empty ROS domain")
    rclpy.init()
    try:
        with tempfile.TemporaryDirectory() as temp:
            verify(args.folder.resolve(),Path(temp)/"server.log")
    finally:
        rclpy.try_shutdown()
