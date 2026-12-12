"""Geometry and ROS messages shared by the live and recorded encoder benches."""
import json
import math
from pathlib import Path
import sys

import xacro
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState

PROJECT = Path(__file__).resolve().parents[3]
URDF = PROJECT / "05_ROS2_Integration/src/tmr_description/urdf/tmr.urdf.xacro"
sys.path.insert(0, str(PROJECT / "03_Firmware/tests"))
from analyze_encoder_distance import DEFAULT_MODEL, coefficient


def track_spacing():
    robot = xacro.process_file(str(URDF))
    joints = {j.getAttribute("name"): j for j in robot.getElementsByTagName("joint")}

    def wheel_y(side):
        origin = joints[f"{side}_wheel_joint"].getElementsByTagName("origin")[0]
        return float(origin.getAttribute("xyz").split()[1])

    return wheel_y("left") - wheel_y("right")


class WheelOdometry:
    def __init__(self):
        model = json.loads(DEFAULT_MODEL.read_text(encoding="utf-8-sig"))
        self.mm_per_count = coefficient(model)
        self.metres_per_count = float(self.mm_per_count / 1000)
        self.counts_per_rev = model["previously_confirmed"]["encoder_counts_per_output_rev"]
        self.spacing = track_spacing()
        self.x = self.y = self.yaw = self.centre_distance = 0.0
        self.left_count = self.right_count = 0

    def update(self, left_ticks, right_ticks, dt, stamp):
        """Integrate vehicle-forward signed increments. dt is in board seconds."""
        dl = left_ticks * self.metres_per_count
        dr = right_ticks * self.metres_per_count
        distance, turn = (dl + dr) / 2, (dr - dl) / self.spacing
        half = turn / 2
        chord = distance * (math.sin(half) / half if half else 1.0)
        self.x += chord * math.cos(self.yaw + half)
        self.y += chord * math.sin(self.yaw + half)
        self.yaw += turn
        self.centre_distance += distance
        self.left_count += left_ticks
        self.right_count += right_ticks

        odom = Odometry()
        odom.header.stamp = stamp
        odom.header.frame_id, odom.child_frame_id = "odom", "base_footprint"
        odom.pose.pose.position.x, odom.pose.pose.position.y = self.x, self.y
        odom.pose.pose.orientation.z = math.sin(self.yaw / 2)
        odom.pose.pose.orientation.w = math.cos(self.yaw / 2)
        if dt:
            odom.twist.twist.linear.x = distance / dt
            odom.twist.twist.angular.z = turn / dt

        tf = TransformStamped(header=odom.header, child_frame_id=odom.child_frame_id)
        tf.transform.translation.x, tf.transform.translation.y = self.x, self.y
        tf.transform.rotation = odom.pose.pose.orientation
        joints = JointState()
        joints.header.stamp = stamp
        joints.name = ["left_wheel_joint", "right_wheel_joint"]
        joints.position = [self.left_count * math.tau / self.counts_per_rev,
                           self.right_count * math.tau / self.counts_per_rev]
        return odom, tf, joints
