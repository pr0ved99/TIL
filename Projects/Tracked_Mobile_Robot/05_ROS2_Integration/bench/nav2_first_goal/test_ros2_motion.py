"""Signed manual targets through the existing DV1 reader. No hardware endpoints."""
import os
import time

import pytest

import ros2_turn as turn
from test_ros2_turn import Samples, session

M = turn.Motion
CASES = [
    (M.FORWARD, "FF", 0.045, 0.0, 500, 500),
    (M.REVERSE, "RR", -0.045, 0.0, -500, -500),
    (M.LEFT, "RF", 0.0, 0.39, -500, 500),
    (M.RIGHT, "FR", 0.0, -0.39, 500, -500),
]


def motion_socket(left, right, release=True):
    ws = session()
    ws.queue[6].update(left_pwm=left * 3 // 10, right_pwm=right * 3 // 10)
    for view in ws.queue:
        if view.get("kind") == "pv_state" and view.get("accepted"):
            view["goal"] = [left, right]
    if not release:
        del ws.queue[8]
        ws.queue[-1]["reason"] = "TIME_LIMIT"
    return ws


def execute(ws, motion, source=None, release=True):
    return turn.execute(ws, (9, 81), source or Samples(),
                        lambda: not release or len(ws.out) < 3,
                        lambda **fields: None, lambda msg: None, motion=motion)


@pytest.mark.parametrize("motion,dirs,v,w,left,right", CASES)
@pytest.mark.parametrize("release", [True, False])
def test_direction(motion, dirs, v, w, left, right, release):
    config = turn.settings(turn.turn_plan(2, motion))
    assert config["directions"] == dirs
    assert config["seconds"] == 2 and config["cap_pm"] == [180, 180]
    assert motion.twist == (v, 0, 0, 0, 0, w)
    ws = motion_socket(left, right, release)
    reason = execute(ws, motion, release=release)
    assert reason == ("RELEASE" if release else "TIME_LIMIT")
    assert ws.out[:1] == ["HELLO"] and ws.out[1].endswith(",v=" + config["wire"])
    assert ",q=2," in ws.out[2] and f",l={left},r={right},age=" in ws.out[2]
    assert ws.out[3:] == (["BV,RELEASE,b=9,s=3,q=3,sel=1"] if release else [])


@pytest.mark.parametrize("motion,dirs,v,w,left,right", CASES)
def test_wrong_direction_is_never_sent(motion, dirs, v, w, left, right):
    d = turn.Drive(turn.turn_plan(2, motion))
    d.boot, d.ws, d.q = 9, 3, 2
    for bad in ((-left, right), (left, -right), (left, 0), (501, right)):
        wire = f"BV,DV1_SET,b=9,s=3,q=2,k=122,sel=1,l={bad[0]},r={bad[1]},age=1"
        with pytest.raises(ValueError):
            turn.validate(d, wire, motion=motion)
    for field in ("left_pwm", "right_pwm"):
        ws = motion_socket(left, right)
        ws.queue[6][field] *= -1
        with pytest.raises(ValueError, match="board guard"):
            execute(ws, motion, release=False)
        assert len(ws.out) == 4 and ws.out[-1].startswith("BV,RELEASE,")


@pytest.mark.parametrize("motion", list(M))
def test_wrong_ros_sample_is_released(motion):
    class Swapped(Samples):
        def _exchange(self, yaw, *, linear=0.0):
            return super()._exchange(-yaw, linear=-linear)

    ws = motion_socket(*motion.goals)
    with pytest.raises(ValueError, match="unexpected ROS sample"):
        execute(ws, motion, Swapped())
    assert [s.split(",")[1] for s in ws.out[1:]] == ["DV1_RUN", "RELEASE"]


@pytest.mark.parametrize("motion", [M.LEFT, M.FORWARD, M.REVERSE, "RIGHT", None])
@pytest.mark.parametrize("kwargs", [dict(seconds=5), dict(drop_control=True)])
def test_legacy_options_only_for_original_turn(motion, kwargs):
    ws = session()
    with pytest.raises(ValueError):
        turn.execute(ws, (9, 81), Samples(), lambda: True, print, print,
                     motion=motion, **kwargs)
    assert not ws.out


@pytest.mark.skipif(os.environ.get("TMR_LOCAL_DDS_TEST") != "1", reason="local only")
def test_manual_twist_stamped_round_trip():
    source = turn.LocalTwist("manual_test")
    try:
        time.sleep(0.4)
        for motion, _, _, _, left, right in CASES:
            ws = motion_socket(left, right)
            assert execute(ws, motion, source) == "RELEASE"
            assert f",l={left},r={right},age=" in ws.out[2]
    finally:
        source.close()
