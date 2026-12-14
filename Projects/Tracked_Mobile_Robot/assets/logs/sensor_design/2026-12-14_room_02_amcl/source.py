"""Read measured samples for scoring. This module is never loaded by the AMCL playback."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image
import yaml
import rosbag2_py
from rclpy.serialization import deserialize_message
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import OccupancyGrid
from sensor_msgs.msg import LaserScan

HERE = Path(__file__).resolve().parent
ROOM = HERE.parent / "2026-12-14_room_02"
RUN = ROOM / "run02"
SEP = HERE.parent / "2026-12-14_sensor_link_18"
sys.path.insert(0,str(SEP))
from analyze import stamp, yaw, mount
LAYERS = json.loads((ROOM/"layers.json").read_text())
ORIGIN = np.array(LAYERS["origin"][:2])
STEP = LAYERS["resolution_m"]
ORIGINAL = json.loads((RUN/"path_check.json").read_text())
HALF = np.abs(ORIGINAL["footprint_m"]).max(axis=0)
SEVEN = np.array([r['index'] for r in ORIGINAL['overlaps']])
MIRROR = np.array(LAYERS['marks_m']['mirror'])
BARRIER = np.array(LAYERS['marks_m']['barrier'])


def grid(folder):
    info=yaml.safe_load((folder / "room.yaml").read_text())
    assert info['origin']==LAYERS['origin'] and info['resolution']==STEP
    return np.asarray(Image.open(folder/info['image']))[::-1].copy()


RAW = grid(RUN/'grid')
REVIEW = grid(ROOM/'review')


def inputs():
    reader=rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(RUN/"bag"),storage_id="mcap"),
                rosbag2_py.ConverterOptions("", ""))
    ot, scans, ref, maps, static = [], [], [], [], {}
    while reader.has_next():
        topic, raw, t = reader.read_next()
        if topic in ('/tf','/tf_static'):
            for tr in deserialize_message(raw,TFMessage).transforms:
                if topic=='/tf_static':
                    static[tr.child_frame_id]=tr
                elif (tr.header.frame_id,tr.child_frame_id)==('odom','base_footprint'):
                    p=tr.transform.translation
                    ot.append((stamp(tr),p.x,p.y,yaw(tr.transform.rotation)))
        elif topic=='/c1_map/scan':
            scans.append(deserialize_message(raw,LaserScan))
        elif topic=='/pose':
            m=deserialize_message(raw,PoseWithCovarianceStamped)
            p=m.pose.pose
            ref.append((stamp(m),p.position.x,p.position.y,yaw(p.orientation)))
        elif topic=='/map':
            m=deserialize_message(raw,OccupancyGrid)
            origin=m.info.origin.position
            maps.append((t*1e-9,np.array([origin.x,origin.y]),
                         np.asarray(m.data).reshape(m.info.height,m.info.width)))
    odom=np.asarray(ot)
    ref=np.asarray(ref)
    t=np.array([stamp(s) for s in scans])
    assert len(t)==3344 and len(odom)==10156 and len(ref)==389
    assert np.all(np.diff(odom[:,0])>0) and np.all(np.diff(t)>0) and np.all(np.diff(ref[:,0])>0)
    assert odom[0,0]<t[0]<t[-1]<odom[-1,0]
    index=np.searchsorted(t,ref[:,0])
    assert np.array_equal(t[index],ref[:,0])
    odom[:,3]=np.unwrap(odom[:,3])
    op=np.column_stack([np.interp(t,odom[:,0],v) for v in odom[:,1:].T])
    assert np.array_equal(np.where(RAW==254,0,np.where(RAW==0,100,-1)),maps[-1][2])
    return t,op,scans,index,ref[:,1:],maps,mount(static)


def wrap(a):
    return (a+np.pi)%(2*np.pi)-np.pi


def align(t, op, folder):
    tf, pa = [np.loadtxt(folder/name,delimiter=',',skiprows=1) for name in ('map_odom.csv','amcl.csv')]
    assert tf.shape==(len(t),4) and np.max(np.abs(tf[:,0]-t)) <= 1e-6
    assert np.min(np.diff(pa[:,0]))>0
    c,s=np.cos(tf[:,3]),np.sin(tf[:,3])
    full = np.column_stack([tf[:,1]+c*op[:,0]-s*op[:,1],tf[:,2]+s*op[:,0]+c*op[:,1],wrap(tf[:,3]+op[:,2])])
    direct = np.argmin(np.abs(t[:,None]-pa[:,0]),axis=0)
    assert np.max(np.abs(t[direct]-pa[:,0]))<=1e-6
    delta=full[direct]-pa[:,1:4]
    delta[:,2]=wrap(delta[:,2])
    err=float(abs(delta).max())
    assert err<1e-4,err
    return full, direct, err
