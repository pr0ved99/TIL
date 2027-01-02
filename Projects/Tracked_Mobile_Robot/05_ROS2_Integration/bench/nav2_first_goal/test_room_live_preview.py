"""No discovery or device I/O. Exercise the PC input boundary and clock configuration."""
from pathlib import Path
import time
from types import SimpleNamespace

import pytest
import yaml

pytest.importorskip("nav2_msgs")
from room_live_preview import INPUTS, Stationary
from room_preview import NAV, TRAVEL, system_config


def sample(key, when):
    cls, _, frame = INPUTS[key]
    msg = cls()
    msg.header.stamp.sec, msg.header.stamp.nanosec = divmod(when, 10**9)
    msg.header.frame_id = frame
    if key in ("wheel", "odom"):
        msg.child_frame_id = "base_footprint"
        msg.pose.pose.orientation.w = 1.
    return msg


@pytest.mark.parametrize("key", INPUTS)
def test_sensor_frame(key):
    live = Stationary()
    msg = sample(key, time.time_ns())
    msg.header.frame_id = "wrong"
    with pytest.raises(ValueError, match="wrong frame"):
        live.receive(key, msg)
    assert not live.counts[key]


@pytest.mark.parametrize("key", ["wheel", "odom"])
def test_odometry_child(key):
    live = Stationary()
    msg = sample(key, time.time_ns())
    msg.child_frame_id = "map"
    with pytest.raises(ValueError, match="child"):
        live.receive(key, msg)


@pytest.mark.parametrize("key", ["odom", "scan"])
def test_header_rollback(key):
    live = Stationary()
    now = time.time_ns()
    live.receive(key, sample(key, now))
    with pytest.raises(ValueError):
        live.receive(key, sample(key, now-1))


def test_motion_before_seed():
    live = Stationary()
    now = time.time_ns()
    live.receive("odom", sample("odom", now-100_000_000))
    msg = sample("odom", now)
    msg.pose.pose.position.x = .05
    with pytest.raises(ValueError, match="stationary"):
        live.receive("odom", msg)


@pytest.mark.parametrize("bad", ["/clock", "/imu/data", "/odom", "/wheel/odom", "/c1_map/scan"])
def test_require_private_sensor_graph(bad):
    live = Stationary()
    now = time.time_ns()
    for key in INPUTS:
        live.receive(key, sample(key, now))
    def publishers(topic):
        return int(topic != "/clock") + int(topic == bad)
    with pytest.raises(ValueError):
        live.verify(SimpleNamespace(count_publishers=publishers))
    live.verify(SimpleNamespace(count_publishers=lambda t: int(t != "/clock")))


@pytest.mark.parametrize("path", [NAV/"planner.yaml", TRAVEL/"precise_30mm.yaml"])
def test_system_clock_also_applies_to_nested_costmaps(path, tmp_path):
    before = path.read_bytes()
    result = yaml.safe_load(system_config(path, tmp_path).read_text())
    assert path.read_bytes() == before
    assert str(result).count("'use_sim_time': False") == 2
    assert "'use_sim_time': True" not in str(result)


def test_rviz_observes_preview_without_goal_tools():
    config = Path(__file__).with_name("room02_preview.rviz")
    view = yaml.safe_load(config.read_text())["Visualization Manager"]
    assert view["Global Options"]["Fixed Frame"] == "map"
    assert {t["Class"] for t in view["Tools"]} == {
        "rviz_default_plugins/MoveCamera", "rviz_default_plugins/Measure"}
    feeds = {topic["Value"]: d for d in view["Displays"]
             for topic in [d.get("Topic") or d.get("Description Topic")] if topic}
    assert {k for k, d in feeds.items() if d["Enabled"]} == {
        "/map", "/global_costmap/costmap", "/robot_description",
        "/c1_map/scan", "/amcl_pose", "/odom", "/plan"}
    assert not feeds["/local_costmap/costmap"]["Enabled"]
    for key in ("/map", "/amcl_pose", "/global_costmap/costmap", "/local_costmap/costmap"):
        assert feeds[key]["Topic"]["Durability Policy"] == "Transient Local"
    assert feeds["/c1_map/scan"]["Topic"]["Reliability Policy"] == "Best Effort"
