"""Display wheel or wheel/gyro EKF odometry from the read-only STM32 USB bench."""
from pathlib import Path
import sys

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, Shutdown
from launch.conditions import IfCondition
from launch.substitutions import EqualsSubstitution, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import xacro


def generate_launch_description():
    bench = Path(__file__).resolve().parent
    model = bench.parents[1] / "src/tmr_description/urdf/tmr.urdf.xacro"
    description = xacro.process_file(str(model), mappings={"physical_c1": "true"}).toxml()
    mode = LaunchConfiguration("mode")
    ekf_config = bench.parents[1] / "src/tmr_sim/config/ekf.yaml"
    return LaunchDescription([
        DeclareLaunchArgument("port", description="NUCLEO ST-LINK VCP device"),
        DeclareLaunchArgument("mode", default_value="encoder", choices=["encoder", "ekf"]),
        DeclareLaunchArgument("rviz", default_value="true"),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[{"robot_description": ParameterValue(description, value_type=str)}]),
        ExecuteProcess(cmd=[sys.executable, str(bench / "live_odom.py"), LaunchConfiguration("port"),
                            "--mode", mode],
                       output="screen", on_exit=Shutdown(reason="Encoder receiver stopped")),
        Node(package="robot_localization", executable="ekf_node", name="ekf_filter_node",
             condition=IfCondition(EqualsSubstitution(mode, "ekf")),
             parameters=[str(ekf_config), {"use_sim_time": False, "odom0": "/wheel/odom",
                                            "publish_tf": True}],
             remappings=[("odometry/filtered", "/odom")],
             on_exit=Shutdown(reason="EKF stopped")),
        Node(package="rviz2", executable="rviz2", arguments=["-d", str(bench / "encoder.rviz")],
             condition=IfCondition(LaunchConfiguration("rviz")),
             on_exit=Shutdown(reason="Encoder view closed")),
    ])
