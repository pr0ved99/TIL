"""Offline initial conditions for the ROOM-02 weight-4 direction comparison."""
import json
import math

import pytest

pytest.importorskip("nav2_msgs")
from room_motion import REFERENCE, goal, initial_pose


@pytest.mark.parametrize("offset", [-10, -5, 0, 5, 10])
def test_heading_changes_only_yaw_without_accumulating(offset):
    ref = json.loads((REFERENCE/"preview.json").read_text())
    original = dict(ref["initial_pose"])
    result = initial_pose(ref, "weight", offset)
    assert result is not ref["initial_pose"]
    assert math.degrees(result["yaw"] - original["yaw"]) == pytest.approx(offset)
    assert {**result, "yaw": original["yaw"]} == original
    assert ref["initial_pose"] == original and ref["goal_xy_yaw_deg"] == goal()
    assert result == initial_pose(ref, "weight", offset)


@pytest.mark.parametrize("offset", [True, -181, 181, float("nan"), 5.5])
def test_invalid_offset_rejected(offset):
    with pytest.raises(ValueError, match="heading"):
        initial_pose({}, "weight", offset)


@pytest.mark.parametrize("case", ["cancel", "loss", "angle", "baseline", "reference"])
def test_other_cases_keep_their_original_start(case):
    ref = json.loads((REFERENCE/"preview.json").read_text())
    with pytest.raises(ValueError, match="heading"):
        initial_pose(ref, case, 5)
    pose = initial_pose(ref, case, 0)
    if case == "baseline":
        assert [pose["x"], pose["y"], math.degrees(pose["yaw"])] == pytest.approx(goal(0))
    else:
        assert pose == ref["initial_pose"]


@pytest.mark.parametrize("case", ["pursuit", "pursuit15", "pursuit45"])
def test_pursuit_scoped_to_one_controller(case):
    import yaml
    from room_motion import TRAVEL, controller_config
    ref = json.loads((REFERENCE/"preview.json").read_text())
    assert initial_pose(ref, case, 10) == initial_pose(ref, "weight", 10)
    cfg = controller_config(case)
    original = yaml.safe_load((TRAVEL/"precise_30mm.yaml").read_text())
    params = cfg["controller_server"]["ros__parameters"]
    expected = original["controller_server"]["ros__parameters"]
    follow = params.pop("FollowPath")
    expected.pop("FollowPath")
    assert follow["plugin"].endswith("::RegulatedPurePursuitController")
    assert follow["use_collision_detection"] and not follow["allow_reversing"]
    assert follow["use_cost_regulated_linear_velocity_scaling"]
    assert follow["lookahead_dist"] == (.45 if case == "pursuit45" else .28)
    assert 0 < follow["desired_linear_vel"] <= .043
    assert 0 < follow["rotate_to_heading_angular_vel"] <= .39
    if case in ("pursuit15", "pursuit45"):
        expected["general_goal_checker"]["xy_goal_tolerance"] = .015
    assert cfg == original


def test_interruption_scope():
    from room_motion import interruption
    assert interruption("cancel", None) == "cancel"
    assert interruption("loss", None) == "scan"
    assert interruption("pursuit15", None) is None
    for kind in ("scan", "odom", "imu", "wheel", "cancel"):
        assert interruption("pursuit15", kind) == kind
    for case, what in (("reference", "cancel"), ("loss", "wheel"), ("pursuit15", "all")):
        with pytest.raises(ValueError):
            interruption(case, what)


def test_only_pursuit45_waits_for_controller_cancel_result(tmp_path):
    import yaml
    from room_motion import NAV, navigator_config
    for case in ("reference", "baseline", "weight", "loss", "cancel", "pursuit", "pursuit15"):
        assert navigator_config(case, tmp_path) is None
    (tmp_path/"candidate").mkdir()
    actual = yaml.safe_load(navigator_config("pursuit45", tmp_path).read_text())
    params = actual["bt_navigator"]["ros__parameters"]
    assert params.pop("default_cancel_timeout") == 100
    assert actual == yaml.safe_load((NAV/"navigator.yaml").read_text())
