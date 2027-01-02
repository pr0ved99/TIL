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
