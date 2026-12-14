"""Extract only sensor input and mounting geometry. Keep evaluation data separate."""
from pathlib import Path
import sys
import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage
from scan_delta import points

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"2026-12-14_sensor_link_18"))
from analyze import mount,stamp,yaw

SOURCES={"room02":ROOT/"2026-12-14_room_02/run02",
         "room01":ROOT/"2026-12-14_sensor_link_19/run02",
         "turn25":ROOT/"2026-12-14_sensor_link_25/run01"}


def load(name):
    r=rosbag2_py.SequentialReader()
    r.open(rosbag2_py.StorageOptions(uri=str(SOURCES[name]/"bag"),storage_id='mcap'),
           rosbag2_py.ConverterOptions("",""))
    ot,scans,static=[],[],{}
    while r.has_next():
        topic,raw,recv=r.read_next()
        if topic=="/c1_map/scan":
            s=deserialize_message(raw,LaserScan)
            assert s.header.frame_id=="c1_live_laser"
            scans.append(s)
        elif topic in ("/tf","/tf_static"):
            for tf in deserialize_message(raw,TFMessage).transforms:
                if topic=="/tf_static":
                    static[tf.child_frame_id]=tf
                elif (tf.header.frame_id,tf.child_frame_id)==("odom","base_footprint"):
                    p=tf.transform.translation
                    ot.append((stamp(tf),p.x,p.y,yaw(tf.transform.rotation)))
    t=np.array([stamp(s) for s in scans])
    odom=np.array(ot)
    assert np.all(np.diff(t)>0) and np.all(np.diff(odom[:,0])>0)
    assert odom[0,0]<t[0]<t[-1]<odom[-1,0]
    odom[:,3]=np.unwrap(odom[:,3])
    op=np.column_stack([np.interp(t,odom[:,0],col) for col in odom[:,1:].T])
    laser=mount(static)
    return t,op,[points(s,laser) for s in scans]
