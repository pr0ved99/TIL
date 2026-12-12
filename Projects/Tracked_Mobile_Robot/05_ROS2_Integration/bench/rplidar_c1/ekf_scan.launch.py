"""View physical C1 scans in the STM32 wheel/gyro EKF's odom frame."""
from pathlib import Path
import sys

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, Shutdown
from launch.conditions import UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EqualsSubstitution, LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    bench = Path(__file__).resolve().parent
    ekf_launch = bench.parent / "encoder_odom/live.launch.py"
    url = LaunchConfiguration("scan_url")
    return LaunchDescription([
        DeclareLaunchArgument("port", description="NUCLEO ST-LINK VCP device"),
        DeclareLaunchArgument("scan_url", default_value="",
                              description="ESP HTTP scan URL. Omit to start the scan bridge separately."),
        DeclareLaunchArgument("scan_step", default_value="1", choices=["1", "2"],
                              description="Wi-Fi revolutions per frame (1 at 10 Hz, 2 at 5 Hz)"),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(ekf_launch)),
            launch_arguments={"port": LaunchConfiguration("port"), "mode": "ekf", "rviz": "false"}.items(),
        ),
        Node(package="rviz2", executable="rviz2", name="ekf_scan_view",
             arguments=["-d", str(bench / "C1_live.rviz"), "-f", "odom"],
             on_exit=Shutdown(reason="EKF scan view closed")),
        ExecuteProcess(cmd=[sys.executable, str(bench / "live_esp_frame.py"), url,
                            "--scan-step", LaunchConfiguration("scan_step")],
                       condition=UnlessCondition(EqualsSubstitution(url, "")),
                       output="screen", on_exit=Shutdown(reason="Wi-Fi scan bridge stopped")),
    ])
