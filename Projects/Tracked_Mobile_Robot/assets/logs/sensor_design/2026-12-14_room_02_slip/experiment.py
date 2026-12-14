"""Local AMCL only. Modify translations in a temporary copy of filtered odometry."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import rclpy
import rosbag2_py
from rclpy.serialization import deserialize_message, serialize_message
from tf2_msgs.msg import TFMessage
from sensor_msgs.msg import LaserScan
from data import ROOT, SOURCES, load, stamp
from scan_delta import corrections
sys.path.insert(0,str(ROOT/'2026-12-14_room_02_amcl'))
import replay
from local_dds import check_local, UDP

def isolated(work,out,gain,required):
    t,op,clouds=load("room02")
    delta=corrections(t,op,clouds,required)*gain
    cumulative=delta.cumsum(axis=0)
    # Reuse the original filter, which strips all SLAM transforms, maps and poses.
    tmp=work/"base"
    tmp.mkdir()
    assert np.array_equal(replay.amcl_replay.filtered(tmp),t)
    rw=rosbag2_py.ConverterOptions("","")
    src=rosbag2_py.SequentialReader()
    src.open(rosbag2_py.StorageOptions(uri=str(tmp/"isolated"),storage_id="mcap"),rw)
    writer=rosbag2_py.SequentialWriter()
    writer.open(rosbag2_py.StorageOptions(uri=str(work/"isolated"),storage_id="mcap"),rw)
    info=src.get_all_topics_and_types()
    assert {m.name for m in info}=={"/tf","/tf_static","/c1_map/scan"}
    for m in info:
        writer.create_topic(m)
    received=0
    ot=[]
    while src.has_next():
        topic,raw,recv=src.read_next()
        if topic=="/c1_map/scan":
            assert stamp(deserialize_message(raw,LaserScan))==t[received]
            received+=1
        elif topic=="/tf":
            msg=deserialize_message(raw,TFMessage)
            for tf in msg.transforms:
                assert (tf.header.frame_id,tf.child_frame_id)==("odom","base_footprint")
                ts=stamp(tf)
                # Apply only after scan arrival AND after its interpolation bracket.
                # Never change either of the two TF samples used to align that scan.
                n=min(received,np.searchsorted(t,ot[-1][0],side='right') if ot else 0)
                dx,dy=cumulative[n-1] if n else (0.,0.)
                tf.transform.translation.x+=float(dx)
                tf.transform.translation.y+=float(dy)
                ot.append((ts,dx,dy))
            raw=serialize_message(msg)
        writer.write(topic,raw,recv)
    del writer
    ot=np.array(ot)
    assert len(ot)==10156 and received==len(t) and (np.diff(ot[:,0])>0).all()
    actual=np.column_stack([np.interp(t,ot[:,0],z) for z in ot[:,1:].T])
    np.savetxt(out/"delta.csv",np.column_stack([t,delta,actual]),fmt="%.9f",delimiter=",",
               header="time,dx,dy,applied_x,applied_y",comments="")
    print("matches",np.count_nonzero(np.linalg.norm(delta,axis=1)), "final offset",actual[-1],flush=True)
    return list(t)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--gain",type=float,choices=[0.,.5,1.],default=1.)
    parser.add_argument("--rate",type=float,default=5.)
    parser.add_argument("--required",type=int,choices=[2,6],default=2)
    args=parser.parse_args()
    check_local(os.environ)
    if not __debug__ or not all(os.getenv(k)==v for k,v in UDP.items()):
        parser.error('use local_dds.py and a free, isolated domain')
    assert not subprocess.check_output(["ros2","node","list","--no-daemon"]).strip()
    args.out.mkdir()
    args.map="review"
    args.offset=False
    args.alpha4=None
    rclpy.init()
    node=rclpy.create_node("tmr_slip_observer")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)
            replay.amcl_replay.SRC=SOURCES['room02']
            feed=isolated(work,args.out,args.gain,args.required)
            # The upstream playback expects to call filtered() to obtain scan times.
            replay.amcl_replay.filtered=lambda _:feed
            replay.localize(args,node,work)
            (args.out/"parameters.json").write_text(json.dumps(dict(gain=args.gain,rate=args.rate,required=args.required))+"\n")
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__=="__main__":
    main()
