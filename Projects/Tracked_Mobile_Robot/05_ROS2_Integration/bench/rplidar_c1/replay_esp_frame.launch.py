"""Open a recorded ESP32 C1 revolution in RViz, without the sensor connected."""

from pathlib import Path
import sys

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    directory = Path(__file__).resolve().parent
    capture = directory.parents[2] / "assets/logs/esp32_uart_bridge/2026-12-12_rplidar_c1_scan30.txt"
    return LaunchDescription([
        DeclareLaunchArgument("capture", default_value=str(capture)),
        Node(package="tf2_ros", executable="static_transform_publisher",
             name="c1_replay_origin",
             arguments=["--frame-id", "c1_replay_origin",
                        "--child-frame-id", "c1_replay_laser"]),
        ExecuteProcess(cmd=[sys.executable, str(directory / "replay_esp_frame.py"),
                            LaunchConfiguration("capture")], output="screen",
                       on_exit=Shutdown(reason="C1 replay stopped")),
        Node(package="rviz2", executable="rviz2", name="c1_replay_view",
             arguments=["-d", str(directory / "C1_frame_replay.rviz")],
             on_exit=Shutdown(reason="C1 replay view closed")),
    ])
