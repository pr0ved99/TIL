"""View scans from an external C1 driver in the stationary TMR chassis frame."""

from pathlib import Path
import sys

from launch import LaunchDescription
from launch.actions import ExecuteProcess, Shutdown
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import xacro


def generate_launch_description():
    directory = Path(__file__).resolve().parent
    model = directory.parents[1] / "src/tmr_description/urdf/tmr.urdf.xacro"
    description = xacro.process_file(str(model), mappings={"physical_c1": "true"}).toxml()
    # The stationary preview's wheel angles are local to this visualization.
    joints = [("joint_states", "/c1_bench/joint_states")]
    return LaunchDescription([
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[{"robot_description": ParameterValue(description, value_type=str)}],
             remappings=joints),
        Node(package="joint_state_publisher", executable="joint_state_publisher",
             remappings=joints),
        ExecuteProcess(cmd=[sys.executable, str(directory / "post_filter.py")], output="screen",
                       on_exit=Shutdown(reason="C1 filter stopped")),
        Node(package="rviz2", executable="rviz2", name="c1_post_comparison",
             arguments=["-d", str(directory / "C1_post_comparison.rviz")],
             on_exit=Shutdown(reason="C1 comparison closed")),
    ])
