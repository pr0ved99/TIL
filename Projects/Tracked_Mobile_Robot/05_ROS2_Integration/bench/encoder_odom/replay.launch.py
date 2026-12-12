"""Show a recorded encoder drive in RViz using the bag's STM32 sample clock."""
from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import xacro


def generate_launch_description():
    bench = Path(__file__).resolve().parent
    project = bench.parents[2]
    model = project / "05_ROS2_Integration/src/tmr_description/urdf/tmr.urdf.xacro"
    bag = project / "assets/logs/ros2/2026-12-12_encoder_odom_replay/run04"
    description = ParameterValue(xacro.process_file(str(model)).toxml(), value_type=str)
    return LaunchDescription([
        DeclareLaunchArgument("bag", default_value=str(bag)),
        DeclareLaunchArgument("rate", default_value="1.0"),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[{"robot_description": description, "use_sim_time": True}]),
        Node(package="rviz2", executable="rviz2", arguments=["-d", str(bench / "encoder.rviz")],
             parameters=[{"use_sim_time": True}], on_exit=Shutdown(reason="RViz closed")),
        ExecuteProcess(cmd=["ros2", "bag", "play", LaunchConfiguration("bag"), "--clock", "30",
                            "--delay", "3", "--rate", LaunchConfiguration("rate"),
                            "--disable-keyboard-controls"], output="screen"),
    ])
