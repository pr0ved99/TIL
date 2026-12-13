"""Start the receive-only Wi-Fi odometry bench. No robot commands or scan requests."""
from pathlib import Path
import sys

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, Shutdown
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import xacro


def generate_launch_description():
    bench = Path(__file__).resolve().parent
    src = bench.parents[1] / "src"
    model = xacro.process_file(str(src / "tmr_description/urdf/tmr.urdf.xacro"),
                               mappings={"physical_c1": "true"}).toxml()
    return LaunchDescription([
        DeclareLaunchArgument("host_file", default_value="", description="Private ESP32 IPv4 address file"),
        DeclareLaunchArgument("follow_log", default_value="false",
                              description="Read a new capture from a separate recorder on this PC"),
        DeclareLaunchArgument("status_log", description="New status.ndjson.gz path"),
        DeclareLaunchArgument("rviz", default_value="true"),
        DeclareLaunchArgument("view", default_value=str(bench.parent / "rplidar_c1/C1_wifi_ekf.rviz")),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[{"robot_description": ParameterValue(model, value_type=str)}],
             on_exit=Shutdown(reason="Robot transforms stopped")),
        Node(package="robot_localization", executable="ekf_node", name="ekf_filter_node",
             parameters=[str(src / "tmr_sim/config/ekf.yaml"),
                         {"use_sim_time": False, "publish_tf": False, "odom0": "/wheel/odom",
                          "predict_to_current_time": True, "smooth_lagged_data": True,
                          "history_length": 0.5}],
             remappings=[("odometry/filtered", "/tmr_motion/estimate")],
             on_exit=Shutdown(reason="EKF stopped")),
        # Stop prediction as well as the inputs when either sensor goes silent.
        ExecuteProcess(cmd=[sys.executable, str(bench / "wifi_motion.py"),
                            "--host-file", LaunchConfiguration("host_file"),
                            "--log", LaunchConfiguration("status_log")],
                       condition=UnlessCondition(LaunchConfiguration("follow_log")),
                       output="screen", on_exit=Shutdown(reason="Wi-Fi sensor receiver stopped")),
        ExecuteProcess(cmd=[sys.executable, str(bench / "wifi_motion.py"),
                            "--follow-log", LaunchConfiguration("status_log")],
                       condition=IfCondition(LaunchConfiguration("follow_log")),
                       output="screen", on_exit=Shutdown(reason="Local sensor reader stopped")),
        Node(package="rviz2", executable="rviz2", name="tmr_motion_view",
             condition=IfCondition(LaunchConfiguration("rviz")),
             arguments=["-d", LaunchConfiguration("view")],
             on_exit=Shutdown(reason="Motion view closed")),
    ])
