"""Display a saved occupancy map in RViz using the Nav2 map server."""
from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    view = Path(__file__).with_name("C1_partial_map.rviz")
    return LaunchDescription([
        DeclareLaunchArgument("map_file", description="Absolute path to the saved map YAML"),
        Node(package="nav2_map_server", executable="map_server", name="map_server",
             parameters=[{"yaml_filename": LaunchConfiguration("map_file")}]),
        Node(package="nav2_lifecycle_manager", executable="lifecycle_manager",
             name="map_lifecycle_manager",
             parameters=[{"autostart": True, "node_names": ["map_server"]}]),
        Node(package="rviz2", executable="rviz2", arguments=["-d", str(view)],
             on_exit=Shutdown(reason="Map viewer closed")),
    ])
