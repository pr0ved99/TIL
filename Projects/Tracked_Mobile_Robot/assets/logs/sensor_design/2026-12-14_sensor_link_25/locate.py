"""Estimate a single starting pose from stationary scans on the existing map. No drive interfaces."""
from pathlib import Path
import hashlib
import os
import sys
import json
import time
import math
import numpy as np
import rclpy
from rclpy.qos import QoSProfile, DurabilityPolicy
from geometry_msgs.msg import PoseWithCovarianceStamped
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import OccupancyGrid
from tf2_msgs.msg import TFMessage
from visualization_msgs.msg import Marker

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'2026-12-14_sensor_link_23'))
from inputs import stamp, yaw
from seed import candidates, digest
from local_dds import check_local, UDP


def save(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2)+'\n')
    tmp.replace(path)


def main(out):
    node=rclpy.create_node("tmr25_start")
    scans,cloud,pose,match,send=[],[],[],[],[]
    tf_count=0
    used=[]
    tf_last=None
    initial=node.create_publisher(PoseWithCovarianceStamped,"/initialpose",1)
    display=node.create_publisher(Marker,"/tmr25/info",2)
    def grid(m):
        assert hashlib.sha256(np.asarray(m.data,dtype='i1').tobytes()).hexdigest()==digest
        match.append(True)
    def transform(m):
        nonlocal tf_count,tf_last
        for t in m.transforms:
            if t.header.frame_id=='map' and t.child_frame_id=='odom':
                tf_count+=1
                tf_last=time.monotonic()
    def observe(m):
        p=m.pose.pose
        pose.append(dict(t=stamp(m),x=p.position.x,y=p.position.y,yaw=math.degrees(yaw(p.orientation))))
    def scan(m):
        assert m.header.frame_id=='c1_live_laser'
        scans.append(stamp(m))
        if not send and len(cloud)<12:
            j=json.loads((out/'grid/status.json').read_text())
            if not j.get('mount'):return
            x,y,theta=j['mount']
            r=np.asarray(m.ranges)
            idx=np.flatnonzero(np.isfinite(r)&(r>=.25)&(r<=min(m.range_max,15.)))
            a=m.angle_min+idx*m.angle_increment+theta
            used.append(len(scans))
            cloud.append(np.array([x,y])+r[idx,None]*np.stack([np.cos(a),np.sin(a)],axis=1))
    node.create_subscription(OccupancyGrid,'/map',grid,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
    node.create_subscription(TFMessage,'/tf',transform,200)
    node.create_subscription(PoseWithCovarianceStamped,'/amcl_pose',observe,30)
    node.create_subscription(LaserScan,'/c1_map/scan',scan,100)
    def update():
        ready=match and initial.get_subscription_count()>=1 and node.count_subscribers('/c1_map/scan')>=2
        if ready and not (out/'map_ready').exists():
            assert not any("cmd_vel" in name for name,_ in node.get_topic_names_and_types())
            (out/'map_ready').write_text(digest)
        if len(cloud)==12 and not send and ready:
            if min(map(len,cloud))<40:raise ValueError("Too few valid returns")
            options=candidates(np.vstack(cloud))
            save(out/'seeds.json',options)
            if not options:raise ValueError("No position candidate")
            send.append(options[0])
            return
        if send and not (out/'sent.json').exists() and ready:
            j=json.loads((out/'grid/status.json').read_text())
            if j['halt'] or time.time()-scans[-1]>.25 or len(scans)<14:return
            assert not pose and tf_count==0
            x,y,heading=send[0]['pose']
            msg=PoseWithCovarianceStamped()
            msg.header.frame_id='map'
            msg.header.stamp=node.get_clock().now().to_msg()
            p=msg.pose.pose
            p.position.x,p.position.y=x,y
            p.orientation.w=math.cos(math.radians(heading)/2)
            p.orientation.z=math.sin(math.radians(heading)/2)
            initial.publish(msg)
            save(out/'sent.json',dict(time=stamp(msg),seed=send[0],scan_count=len(scans),seed_indices=used))
        age=round(time.time()-scans[-1],3) if scans else None
        tf_age=round(time.monotonic()-tf_last,3) if tf_last is not None else None
        state=dict(tf_age_s=tf_age,scan_count=len(scans),last_age_s=age,poses=len(pose),
                   latest=pose[-1] if pose else None,map_transforms=tf_count)
        save(out/'live.json',state)
        msg=Marker()
        msg.header.frame_id="map"
        msg.ns="position"
        msg.type=Marker.TEXT_VIEW_FACING
        msg.pose.position.x=1.26
        msg.pose.position.y=2.79
        msg.pose.position.z=.32
        msg.pose.orientation.w=1.
        msg.scale.z=.122
        msg.color.a=1.
        msg.color.r,msg.color.g,msg.color.b=1.,.86,.34
        msg.text="TMR25/WAITING"
        if pose and tf_count and age is not None and age<.3 and tf_age<.3:
            last=pose[-1]
            msg.text=f'AMCL#{len(pose)}({last["x"]:+.2f}m,{last["y"]:+.2f}m,{last["yaw"]:+.1f}deg)'
        elif scans:
            msg.text="STOP/CHECK-TF" if age>=.3 or tf_count else "FINDING-POSE"
        display.publish(msg)
    node.create_timer(.2,update)
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()


if __name__=='__main__':
    check_local(os.environ)
    assert all(os.getenv(k)==v for k,v in UDP.items())
    rclpy.init()
    try: main(Path(sys.argv[1]))
    except KeyboardInterrupt: pass
    finally:rclpy.try_shutdown()
