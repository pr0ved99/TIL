"""One local-only mapping session with a saved bag or an explicitly selected sensor source."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import xacro

HERE = Path(__file__).resolve().parent
PREV = HERE.parent/"2026-12-14_sensor_link_18"
sys.path.insert(0,str(PREV))
from run_split import BENCH, run, background, wait, check_local, UDP

C1 = BENCH.parent / "rplidar_c1"


def session(out,args):
    use_sim = "true" if args.replay else "false"
    with ExitStack() as stack:
        def start(name,*cmd):
            return stack.enter_context(background(list(cmd),out/(name+".log")))
        model = None
        if args.replay:
            source = BENCH.parents[1]/"src/tmr_description/urdf/tmr.urdf.xacro"
            robot = xacro.process_file(str(source),mappings={"physical_c1":"true"}).toxml()
            urdf = out/"robot.urdf"
            urdf.write_text(robot)
            model = start("model","ros2","run","robot_state_publisher","robot_state_publisher",str(urdf),
                          "--ros-args","-p","use_sim_time:=true")
        mapper = start("mapping",sys.executable,str(C1/"room_mapper.py"),str(out/"grid"),
                       "--ros-args","-p","use_sim_time:="+use_sim)
        slam = start("slam","ros2","launch","slam_toolbox","online_sync_launch.py",
                     "use_sim_time:="+use_sim,"slam_params_file:="+str(C1/"c1_room.yaml"))
        view = start("rviz","rviz2","-d",str(C1/"C1_room.rviz"),
                     "--ros-args","-p","use_sim_time:="+use_sim)
        wait(lambda:(out/"grid/status.json").exists(),mapper)
        wait(lambda:"Activating" in (out/"slam.log").read_text(),slam)
        if args.replay:
            # Start after the HTTP interruption and before the single W interval.
            play = start("play","ros2","bag","play",str(PREV/"run08/bag"),"--start-offset","67.66",
                         "--disable-keyboard-controls","--delay","2.5","--clock","50","--topics",
                         "/tf","/joint_states","/odom","/c1_live/scan","/c1_live/front_range")
            if play.wait(timeout=40):
                raise RuntimeError("Recorded motion playback failed")
            time.sleep(1)
            assert all(a.poll() is None for a in (model,view,mapper,slam))
            report=json.loads((out/"grid/status.json").read_text())
            print(report)
            assert not report["halt"] and report["forwarded"] >= 125 and report["grid"]["occupied"] > 0
        else:
            args.mapping_nodes = dict(mapper=mapper,slam=slam,view=view)
            if run(out,args):
                raise RuntimeError("Read failure.json and the sensor logs")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replay",action="store_true")
    mode.add_argument("--host-file",type=Path)
    parser.add_argument("--browser-log",type=Path,help="Optional read-only status_view.py log from this PC")
    parser.add_argument("--boot",type=int)
    parser.add_argument("--state",choices=("locked","disarmed"))
    args=parser.parse_args()
    if args.browser_log and args.replay:
        parser.error("Replay does not need a browser")
    check_local(os.environ)
    if any(os.getenv(k)!=v for k,v in UDP.items()):
        parser.error("Use local_dds.py")
    if args.host_file and (args.boot is None or not args.state):
        parser.error("Missing confirmed boot ID and stationary state")
    if subprocess.check_output(["ros2","node","list","--no-daemon"]).strip():
        parser.error("Select an unused local ROS domain")
    args.out.mkdir()
    session(args.out.resolve(),args)
