"""PC-only setup first. Receive disarmed telemetry and request C1 scans only after explicit start."""
from contextlib import ExitStack
from pathlib import Path
import sys, os, time, json, signal
from urllib.parse import urlsplit

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'2026-12-14_sensor_link_18'))
from run_split import BENCH, background, wait, check_start, stop_pose, address
from local_dds import check_local, UDP


def main(work):
    out=work/'run01'
    out.mkdir()
    c1=BENCH.parent/'rplidar_c1'
    with ExitStack() as stack:
        def start(name,*cmd):
            return stack.enter_context(background(list(cmd),out/(name+'.log')))
        mapper=start('masked',sys.executable,str(c1/'room_mapper.py'),str(out/'grid'))
        wait(lambda:(out/'grid/status.json').exists(),mapper)
        initial=start('locate',sys.executable,str(here/'locate.py'),str(out))
        wait(lambda:(out/'map_ready').exists(),initial)
        print("Map checked. No robot access until GO",flush=True)
        begin=time.monotonic()
        while not (work/'GO').exists():
            if (work/'STOP').exists() or time.monotonic()-begin>1200:return
            time.sleep(.1)
        host=work/'host'
        ip=urlsplit(address(host)).hostname
        if ip=="127.0.0.1" or list(Path("/dev").glob("ttyACM*")):raise RuntimeError("Check source/power")
        boot=int((work/'GO').read_text())
        topics="/tf /tf_static /c1_live/scan /c1_map/scan /c1_live/front_range /initialpose /amcl_pose /map".split()
        topics+="/wheel/odom /imu/data /joint_states /odom /tmr_motion/estimate".split()
        rec=start("record","ros2","bag","record","-s","mcap","--disable-keyboard-controls",
                  "-o",str(out/'bag'),"--topics",*topics)
        wait(lambda: "Recording..." in (out/"record.log").read_text(), rec)
        raw=out/"status.ndjson.gz"
        pose=start("launch","ros2","launch",str(BENCH/'wifi_motion.launch.py'),"follow_log:=true",
                   "rviz:=false","status_log:="+str(raw))
        wait(lambda: "Waiting for new raw capture" in (out/"launch.log").read_text(), pose)
        def subscribed():
            text=(out/'record.log').read_text()
            return all(f"Subscribed to topic '{k}'" in text for k in topics if not k.startswith('/c1_live'))
        wait(subscribed,rec)
        direct=out/'direct.ndjson.gz'
        browser=work/'ui.jsonl'
        assert browser.is_file()
        pair=start("pair",sys.executable,str(BENCH/'paired_status.py'),str(direct),str(browser),str(raw))
        capture=start("capture",sys.executable,str(BENCH/'wifi_motion.py'),"--host-file",str(host),
                      "--log",str(direct),"--capture-only")
        stack.callback(stop_pose,pose)
        time.sleep(2)
        assert raw.with_suffix(".matched").exists()
        check_start(raw,boot,{("DISARMED",reason) for reason in ("BOOT","DISARM","ESTOP_RESET")})
        procs=dict(odom=pose,pair=pair,raw=capture,record=rec,masked=mapper,locate=initial)
        assert all(v.poll() is None for v in procs.values())
        assert not (work/'STOP').exists()
        procs['scan']=start('scan',sys.executable,str(c1/'live_esp_frame.py'),
                          f"http://{ip}:8080/c1/scan","--scan-step","1","--wait-for-recorder",
                          "--fast-retry","--wait-for-mapper")
        deadline=time.monotonic()+900
        while not (work/'STOP').exists() and time.monotonic()<deadline:
            bad=[key for key,v in procs.items() if v.poll() is not None]
            j=json.loads((out/'grid/status.json').read_text())
            if bad or j['halt']:
                (out/'failure.json').write_text(json.dumps(dict(processes=bad,halt=j['halt'])))
                print("Session stop",bad,j['halt'],flush=True)
                # Keep the surviving independent records open for controlled shutdown.
                while not (work/'STOP').exists() and time.monotonic()<deadline:
                    time.sleep(.1)
                break
            time.sleep(.1)
        (out/'ended.json').write_text(json.dumps(dict(time=time.time(),requested=(work/'STOP').exists(),
                                  last_grid=json.loads((out/'grid/status.json').read_text()))))
        print('Recording ending',flush=True)


if __name__=='__main__':
    check_local(os.environ)
    assert all(os.getenv(k)==v for k,v in UDP.items())
    main(Path(sys.argv[1]))
