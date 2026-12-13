"""Replay the last 120 run04 messages on loopback and check separation from ROS."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from analyze import HERE, bag, stamp, when
from map_replay import background

BENCH = HERE.parents[3] / "05_ROS2_Integration/bench/encoder_odom"
sys.path.insert(0,str(HERE.parent/"2026-12-14_sensor_link_17"))
import loopback
from local_dds import check_local


def wait(condition, proc, seconds=15):
    end = time.monotonic()+seconds
    while time.monotonic() < end:
        if condition():
            return
        if proc.poll() is not None:
            raise RuntimeError(f"{proc.args[0]} exited early")
        time.sleep(.04)
    raise TimeoutError("Startup or replay timed out")


def simulate(out, early):
    with gzip.open(HERE/"run04/status.ndjson.gz") as src:
        rows = list(map(json.loads,src))[-120:]
    if early:
        # Inject an extra stall, leaving 40 real payloads and their original
        # spacings after it. Keep the physical run04 file untouched.
        delay = 310 - (rows[-40]["elapsed_ms"] - rows[-41]["elapsed_ms"])
        for row in rows[-40:]:
            row["elapsed_ms"] += delay
    loopback.SOURCE = out/"source.ndjson.gz"
    with gzip.open(loopback.SOURCE, "xt") as dest:
        for row in rows:
            print(json.dumps(row),file=dest)
    loopback.serve(out,None)


def check(out, early):
    raw = str(out/"status.ndjson.gz")
    topics = "/wheel/odom /imu/data /joint_states /tf_static /tf /odom /tmr_motion/estimate".split()
    recorder = ["ros2","bag","record","-s","mcap","--disable-keyboard-controls",
                "-o",str(out/"bag"),"--topics",*topics]
    reader = ["ros2","launch",str(BENCH/"wifi_motion.launch.py"),"follow_log:=true",
              "rviz:=false","status_log:="+raw]
    capture = [sys.executable,str(BENCH/"wifi_motion.py"),"--capture-only","--log",raw,
               "--host-file",str(out/"host")]
    mock = [sys.executable,__file__,str(out),"--simulate"] + (["--early"] if early else [])
    with background(mock,out/"mock.log") as server, \
         background(recorder,out/"record.log") as rec:
        wait(lambda:(out/"host").exists(),server)
        assert (out/"host").read_text().startswith("127.0.0.1:")
        wait(lambda:"Recording..." in (out/"record.log").read_text(),rec)
        with background(reader,out/"launch.log") as ros:
            wait(lambda:"Waiting for new raw capture" in (out/"launch.log").read_text(),ros)
            with background(capture,out/"capture.log") as client:
                wait(lambda:ros.poll() is not None,client,22)
                if early:
                    time.sleep(3)
                assert client.poll() is None
        assert server.wait(5)==0
    log=(out/"launch.log").read_text()
    assert "not updated within 250 ms" in log,log[-900:]
    server=json.loads((out/"server.json").read_text())
    with gzip.open(out/"source.ndjson.gz") as src,gzip.open(raw) as dest:
        rows=list(map(json.loads,dest))
        assert [r["status"] for r in rows]==[json.loads(line)["status"] for line in src]
    assert len(rows)==server["sent"]==120 and server["client_data_frames"]==0
    tail = 40 if early else 4
    gap=rows[-tail]["elapsed_ms"] - rows[-tail-1]["elapsed_ms"]
    assert gap>250
    data,_ = bag(out)
    assert len(data["/odom"])==len(data["/tf"])>80
    for m,tf in zip(data["/odom"],data["/tf"]):
        assert m.header==tf.header and m.child_frame_id==tf.child_frame_id
        assert m.pose.pose.orientation==tf.transform.rotation
        assert (m.pose.pose.position.x,m.pose.pose.position.y)==(tf.transform.translation.x,tf.transform.translation.y)
    before=when(rows[-tail-1])
    held=(stamp(data["/odom"][-1])-before)*1000
    assert held<=250
    assert all(stamp(m)<when(rows[-tail]) for k in ("/odom","/tf","/imu/data","/wheel/odom") for m in data[k])
    return dict(raw_rows=len(rows),raw_matches_source=True,tail_rows_after_gap=tail,
                client_application_frames=server["client_data_frames"],gap_ms=round(gap,3),
                odom_tf_pairs=len(data["/odom"]),last_pre_gap_rx_to_final_odom_ms=round(held,3),
                pose_restarted=False,recorder_live_after_ros_exit=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--simulate",action="store_true")
    parser.add_argument("--early",action="store_true",help="Inject an additional 310 ms arrival gap")
    args=parser.parse_args()
    out=args.out.resolve()
    if args.simulate:
        simulate(out,args.early)
    else:
        check_local(os.environ)
        if subprocess.check_output(["ros2","node","list","--no-daemon"]).strip():
            parser.error("Choose an unused domain")
        out.mkdir()
        result = json.dumps(check(out,args.early),indent=2)
        (out/"check.json").write_text(result+"\n")
        print(result)
