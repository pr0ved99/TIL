"""PC-only costmap configuration and evidence boundary."""
from copy import deepcopy
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

pytest.importorskip("nav2_msgs")
from nav2_msgs.msg import Costmap
from room_costmaps import Costmaps, MAPS, grid, insert_layer, layer_config
from room_preview import NAV, TRAVEL, system_config


@pytest.mark.parametrize("server,source", [("global", NAV/"planner.yaml"),
                                           ("local", TRAVEL/"precise_30mm.yaml")])
@pytest.mark.parametrize("system", [True, False])
def test_overlay_on_copy(tmp_path, server, source, system):
    before = source.read_bytes()
    base = system_config(source, tmp_path) if system else source
    expected = yaml.safe_load(base.read_text())
    data = yaml.safe_load(layer_config(base, tmp_path).read_text())
    assert before == source.read_bytes()
    name = server+"_costmap"
    cfg = data[name][name]["ros__parameters"]
    assert cfg["use_sim_time"] == (not system)
    assert cfg["plugins"] == ["static_layer", "c1_obstacles", "inflation_layer"]
    with pytest.raises(ValueError):
        insert_layer(deepcopy(data))
    layer = cfg.pop("c1_obstacles")
    assert layer["combination_method"] == 2 and not layer["footprint_clearing_enabled"]
    assert layer["plugin"] == "nav2_costmap_2d::ObstacleLayer"
    src = layer["c1"]
    assert src["topic"] == "/c1_map/scan" and src["data_type"] == "LaserScan"
    assert src["marking"] and src["clearing"] and not src["inf_is_valid"]
    assert src["expected_update_rate"] == .3
    assert src["min_obstacle_height"] <= .12215 <= src["max_obstacle_height"]
    assert src["raytrace_max_range"] >= src["obstacle_max_range"]
    cfg["plugins"].remove("c1_obstacles")
    assert data == expected


ROOM = SimpleNamespace(grid=np.zeros((2, 3)), origin=(0., 0.), step=.05)


def message(sec=10):
    m = Costmap()
    m.header.frame_id = "map"
    m.header.stamp.sec = sec
    m.metadata.origin.orientation.w = 1.
    m.metadata.resolution = .05
    m.metadata.size_x, m.metadata.size_y = 3, 2
    m.data = [0, 1, 252, 253, 254, 255]
    return m


def test_grid_preserves_costs():
    msg = message()
    assert grid(msg, ROOM).tolist() == [[0, 1, 252], [253, 254, 255]]
    msg.metadata.origin.position.y = .05
    with pytest.raises(ValueError):
        grid(msg, ROOM)


def test_need_fresh_grids_and_two_scan_subscribers(tmp_path):
    node = SimpleNamespace(create_subscription=lambda *args: None,
                           get_subscriptions_info_by_topic=lambda topic: [],
                           count_publishers=lambda topic: 1, create_client=lambda *args: None)
    watch = Costmaps(node, ROOM, "c1")
    now = 11_000_000_000
    for key in MAPS:
        watch.receive(key, message())
        watch.receive(key, message())
    assert not watch.ready(now)
    for key in MAPS:
        watch.receive(key, message(11))
    assert watch.ready(now)
    assert not watch.ready(now+1_000_000_001)
    with pytest.raises(ValueError, match="subscription"):
        watch.capture(tmp_path, now, {})
    assert not (tmp_path/"costmaps.npz").exists()


def test_rejected_plan_preserves_failure_and_never_recancels(tmp_path, monkeypatch):
    import json
    import room_preview as runner
    from nav2_msgs.action import NavigateToPose
    from geometry_msgs.msg import PoseWithCovarianceStamped

    class Finished:
        def __init__(self, value):
            self.value = value

        def result(self):
            return self.value

        def done(self):
            return True

    handle = SimpleNamespace(accepted=True, status=runner.ABORTED)
    action = SimpleNamespace(send_goal_async=lambda request: Finished(handle))
    reply = SimpleNamespace(status=runner.ABORTED, result=NavigateToPose.Result(error_code=208))
    adapter = SimpleNamespace(started=True, result=Finished(reply), poll=lambda: None,
                              pc=SimpleNamespace(cause="failed", pending=None))
    watch = SimpleNamespace(out=tmp_path, sample=lambda *args: None)
    monkeypatch.setattr(runner, "check_graph", lambda node: None)
    monkeypatch.setattr(runner, "collect", lambda *args: None)
    monkeypatch.setattr(runner, "spin", lambda node, timeout, predicate: predicate())
    pose = PoseWithCovarianceStamped()
    pose.pose.pose.orientation.w = 1.
    with pytest.raises(ValueError, match="Nav2 ABORTED: 208"):
        runner.run_action(None, adapter, action, {}, {}, lambda: {}, [pose], [], watch)
    report = json.loads((tmp_path/"aborted.json").read_text())
    assert report["error_code"] == 208 and report["status"] == "ABORTED"
    assert not report["path_xy"] and "canceled_at" not in report
