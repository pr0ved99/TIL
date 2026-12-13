"""Feed observed, pose-bracketed C1 scans to SLAM. No robot or command interface."""
import argparse
from collections import deque
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.time import Time
from nav_msgs.msg import OccupancyGrid, Odometry
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformListener, TransformException
from visualization_msgs.msg import Marker
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"encoder_odom"))
from local_dds import check_local


def stamp(m):
    return m.header.stamp.sec * 10**9 + m.header.stamp.nanosec


def mask_chassis(scan, x, y, yaw):
    """Only edit this subscriber's message. Preserve the raw scan on its own topic."""
    if scan.header.frame_id != "c1_live_laser" or len(scan.ranges) != 720:
        raise ValueError("Unexpected C1 frame or number of samples")
    angles = scan.angle_min + scan.angle_increment*np.arange(len(scan.ranges)) + yaw
    rays = np.asarray(scan.ranges)
    i = np.flatnonzero(np.isfinite(rays) & (rays >= scan.range_min))
    px = x + rays[i]*np.cos(angles[i])
    py = y + rays[i]*np.sin(angles[i])
    inside = i[(np.abs(px) <= .135) & (np.abs(py) <= .134)]
    rays[inside] = np.nan
    return len(inside)


def write_file(path, data):
    tmp = path.with_suffix(path.suffix+".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def save_grid(out, m):
    """Commit a matched PGM and YAML at a new revision, then update the pointer."""
    info = m.info
    grid = np.asarray(m.data, dtype=np.int8).reshape(info.height,info.width)
    if m.header.frame_id != "map" or not np.isin(grid,[-1,0,100]).all():
        raise ValueError("Expected trinary SLAM grid in map frame")
    origin = info.origin
    q = origin.orientation
    yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
    config = dict(mode="trinary", resolution=round(info.resolution,6),
                  origin=[origin.position.x,origin.position.y,yaw],
                  negate=0,occupied_thresh=.65,free_thresh=.196)
    digest = hashlib.sha256(grid.tobytes()).hexdigest()
    revision = hashlib.sha256((str(grid.shape)+str(config)+digest).encode()).hexdigest()[:16]
    name = f"room_{revision}.pgm"
    pixels = np.where(grid[::-1]==100,0,np.where(grid[::-1]==0,254,205)).astype('u1')
    if not (out/name).exists():
        write_file(out/name, f"P5\n{info.width} {info.height}\n255\n".encode()+pixels.tobytes())
    write_file(out/"room.yaml",yaml.safe_dump(dict(image=name,**config),sort_keys=False).encode())
    return dict(width=info.width,height=info.height,grid_sha256=digest,image=name,
                occupied=int((grid==100).sum()),free=int((grid==0).sum()))


class Mapper(Node):
    def __init__(self,out):
        super().__init__("tmr_room_input")
        self.out = out
        self.tf = Buffer()
        self.listener = TransformListener(self.tf,self)
        self.pub = self.create_publisher(LaserScan,"/c1_map/scan",10)
        self.poses, self.pending = deque(maxlen=90),deque()
        self.stats = dict(scans=0,forwarded=0,skipped_start=0,masked=0,poses=0,
                          maps=0,grid=None,front=None,halt=None,peak_scan_ms=0.)
        self.first_scan, self.last_scan, self.mount = None,None,None
        self.create_subscription(Odometry,"/odom",self.odom,100)
        self.create_subscription(LaserScan,"/c1_live/scan",self.scan,qos_profile_sensor_data)
        self.create_subscription(Marker,"/c1_live/front_range",self.front,10)
        self.create_subscription(OccupancyGrid,"/map",self.grid,
                                 QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_timer(.1,self.check)
        self.report()

    def front(self,m):
        self.stats["front"] = m.text

    def report(self):
        self.stats.update(pc_ns=time.time_ns(),pending=len(self.pending))
        write_file(self.out/"status.json",(json.dumps(self.stats,indent=2)+"\n").encode())

    def halt(self,why):
        if self.stats["halt"] is None:
            self.stats["halt"] = why
            self.get_logger().error("STOP MAPPING: "+why)
            self.report()

    def check(self):
        if self.last_scan is not None:
            now = self.get_clock().now().nanoseconds
            if now-self.last_scan > 300_000_000:
                self.halt("C1 data stale")
            elif self.poses and now-self.poses[-1] > 250_000_000:
                self.halt("Odometry stale")
            elif not self.poses and now-self.first_scan > 250_000_000:
                self.halt("Waiting for odometry")
        self.report()

    def grid(self,m):
        if not self.stats["halt"]:
            self.stats["grid"] = save_grid(self.out,m)
            self.stats["maps"] += 1
            self.report()

    def odom(self,m):
        if self.stats["halt"]:
            return
        t = stamp(m)
        if m.header.frame_id!="odom" or m.child_frame_id!="base_footprint":
            return self.halt("Unexpected odometry frames")
        if self.poses and not 0 < t-self.poses[-1] <= 250_000_000:
            return self.halt("Odometry discontinuity")
        self.poses.append(t)
        self.stats["poses"] += 1
        p,q=m.pose.pose.position,m.pose.pose.orientation
        self.stats["odom_xy_yaw_deg"]=[round(p.x,4),round(p.y,4),
            round(math.degrees(math.atan2(2*q.w*q.z,1-2*q.z*q.z)),2)]
        self.feed()

    def scan(self,m):
        if self.stats["halt"]:
            return
        t = stamp(m)
        if self.last_scan is not None:
            dt = (t-self.last_scan)/1e6
            self.stats["peak_scan_ms"] = round(max(dt,self.stats["peak_scan_ms"]),3)
            if not 0 < dt <= 300:
                return self.halt("C1 discontinuity")
        if self.first_scan is None:
            self.first_scan = t
        self.last_scan = t
        self.stats["scans"] += 1
        self.pending.append(m)
        if len(self.pending)>4:
            return self.halt("Missing odometry or static transform")
        self.feed()

    def feed(self):
        if not self.pending or not self.poses:
            return
        if self.mount is None:
            try:
                p = self.tf.lookup_transform("base_footprint","c1_live_laser",Time()).transform
            except TransformException:
                return
            q = p.rotation
            self.mount = (p.translation.x,p.translation.y,
                          math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z)))
            self.stats["mount"] = self.mount
        while self.pending and stamp(self.pending[0]) < self.poses[-1]:
            m = self.pending.popleft()
            if stamp(m) <= self.poses[0]:
                if self.stats["forwarded"]:
                    return self.halt("Scan outside odometry history")
                self.stats["skipped_start"] += 1
                continue
            self.stats["masked"] += mask_chassis(m,*self.mount)
            self.pub.publish(m)
            self.stats["forwarded"] += 1


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    args,ros_args=parser.parse_known_args()
    check_local(os.environ)
    args.out.mkdir()
    rclpy.init(args=ros_args)
    node=Mapper(args.out)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt,ExternalShutdownException):
        pass
    finally:
        node.report()
        node.destroy_node()
        rclpy.try_shutdown()
