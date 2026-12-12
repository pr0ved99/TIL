"""View ESP32 USB or Wi-Fi C1 scans in the stationary TMR chassis frame."""

from pathlib import Path
import sys

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import xacro


def generate_launch_description():
    directory = Path(__file__).resolve().parent
    model = directory.parents[1] / "src/tmr_description/urdf/tmr.urdf.xacro"
    description = xacro.process_file(str(model), mappings={"physical_c1": "true"}).toxml()
    joints = [("joint_states", "/c1_bench/joint_states")]
    return LaunchDescription([
        DeclareLaunchArgument("port", default_value="/dev/ttyACM0",
                              description="ESP32 USB serial device or http://ESP_IP/c1/scan"),
        DeclareLaunchArgument("scan_step", default_value="1", choices=["1", "2"],
                              description="Wi-Fi revolutions per frame (1 at 10 Hz, 2 at 5 Hz)"),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[{"robot_description": ParameterValue(description, value_type=str)}],
             remappings=joints),
        Node(package="joint_state_publisher", executable="joint_state_publisher",
             remappings=joints),
        ExecuteProcess(cmd=[sys.executable, str(directory / "live_esp_frame.py"),
                            LaunchConfiguration("port"), "--scan-step", LaunchConfiguration("scan_step")],
                       output="screen",
                       on_exit=Shutdown(reason="Live C1 bridge stopped")),
        Node(package="rviz2", executable="rviz2", name="c1_live_view",
             arguments=["-d", str(directory / "C1_live.rviz")],
             on_exit=Shutdown(reason="Live C1 view closed")),
    ])
