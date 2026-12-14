"""Load a fixed grid and localize only. No drivers, navigation server or control tools."""
import sys, subprocess, os, time
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'2026-12-14_sensor_link_18'))
from map_replay import background
from local_dds import check_local, UDP
check_local(os.environ)
assert all(os.environ.get(k)==v for k,v in UDP.items())
assert not subprocess.check_output(['ros2','node','list','--no-daemon']).strip()
folder=Path(sys.argv[1])
grid=here.parent/'2026-12-14_sensor_link_19/run02/grid/room.yaml'
with background(['ros2','launch','nav2_bringup','localization_launch.py','use_sim_time:=False',
                 'autostart:=True','use_composition:=False','map:='+str(grid),
                 'params_file:='+str(here/'localization.yaml')],folder/'nav.log') as loc, \
     background(['rviz2','-d',str(here/'TMR25_AMCL.rviz')],folder/'rviz.log') as rviz:
    (folder/'view_pids').write_text(f'{loc.pid} {rviz.pid}')
    while not (folder/'stop_view').exists():
        if loc.poll() is not None or rviz.poll() is not None:
            raise RuntimeError('Check Nav2 and RViz logs')
        time.sleep(.2)
