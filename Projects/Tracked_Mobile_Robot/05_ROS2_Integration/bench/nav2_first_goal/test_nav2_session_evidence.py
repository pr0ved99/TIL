"""Read-only checks on the four isolated action runs. Never runs Gazebo."""
import json

import pytest

pytest.importorskip("nav2_msgs")
import analyze_nav2_session as audit
from nav2_session_plot import render


def test_no_simulator_fallback_or_mixed_modes():
    from goal60 import params30, runner30
    with pytest.raises(ValueError):
        runner30(with_session=True)
    with pytest.raises(ValueError):
        runner30(500, force_abort=True)
    with pytest.raises(ValueError):
        params30(200, force_abort=True)
    assert params30(500, force_abort=True) == params30(500).replace(
        b"movement_time_allowance: 10.0", b"movement_time_allowance: 2.0")


@pytest.mark.parametrize("root", [audit.HERE, audit.HERE/"recheck"])
def test_audit_all_inputs_and_outputs(root):
    saved = audit.comparison(root)
    assert saved == json.loads((root/"summary.json").read_text())
    if root == audit.HERE:
        assert render(root, saved) == (root/"compare.html").read_text()
    assert saved["arrive"]["world"]["within"] and saved["arrive"]["estimate"]["within"]
    assert saved["cancel"]["delayed_blocked"] == 3
    assert saved["progress"]["code"] == 105
    assert saved["distance"]["phase"] == "LINK_ABORTED"
    assert saved["distance"]["sets"] > saved["distance"]["applied"]
    assert all(not r["post_nonzero"] and r["zeros"] > 50 for r in saved.values())


@pytest.mark.parametrize("corruption", ["echo", "early_set", "source", "restart", "ack",
                                        "owner", "reported", "crc", "false_success"])
def test_reject_inconsistent_evidence_even_without_digest(corruption):
    case = "distance" if corruption == "false_success" else "arrive"
    root = audit.HERE/case
    data, rows, run = [json.loads((root/(key+".json")).read_text())
                       for key in ("session", "timeline", "run")]
    if corruption == "echo":
        data["published"][0][2:] = [500, 500]
    elif corruption == "early_set":
        data["ws"][0][1] = data["ws"][1][1]
    elif corruption == "source":
        data["ws"][1][4][0] += 1
    elif corruption == "restart":
        data["pwm"].append([data["observed_ms"], 10, 10])
    elif corruption == "ack":
        data["ws"][-1][3] = False
    elif corruption == "owner":
        data["after_close"][1]["owner"] = 2
    elif corruption == "reported":
        data["views"][-1][1]["applied"] += 1
    elif corruption == "crc":
        data["feedback"][-1][1] += "0"
    else:
        data["returned"] = True
    with pytest.raises(ValueError):
        audit.session_check(data, rows, run, case)


@pytest.mark.parametrize("root", [audit.TRAVEL, audit.TRAVEL/"recheck"])
def test_ground_travel_goal(root):
    saved = audit.comparison(root, travel=True)
    assert saved == json.loads((root/"summary.json").read_text())
    run = saved["travel"]
    assert (run["status"], run["code"], run["reason"]) == (4, 0, "RELEASE")
    assert run["goal_cm"] == 60 and min(run["counts"]) > 2100
    assert run["world"]["within"] and run["estimate"]["within"]
    assert run["post_nonzero"] == 0


def test_travel_rejects_a_track_below_the_old_limit():
    folder = audit.TRAVEL/"travel"
    data, rows, run = (json.loads((folder/f"{name}.json").read_text())
                       for name in ("session", "timeline", "run"))
    data["views"][-1][1]["counts"][1] = 2099
    with pytest.raises(ValueError, match="both tracks"):
        audit.session_check(data, rows, run, "travel")


def test_reproduce_before_and_after_plot():
    from nav2_travel_plot import render as travel_plot
    assert travel_plot() == (audit.TRAVEL/"compare.html").read_text()
