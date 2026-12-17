"""Companion cancel run. Change only Nav2's wait for a halted action result."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

from run_live import ROOM_RUN, simulate

sys.path.insert(0, str(ROOM_RUN.with_name("2026-12-14_sensor_link_26")))
import plan


def compare(folder):
    launch = plan.background
    overrides = []

    def background(args, log):
        if Path(args[0]).name == "bt_navigator":
            overrides.append("default_cancel_timeout:=100")
            args = [*args, "-p", overrides[-1]]
        return launch(args,log)

    with patch.object(plan, "background", background):
        simulate("cancel",folder)
    assert overrides == ["default_cancel_timeout:=100"]
    (folder/"override.json").write_text(json.dumps({"bt_navigator": overrides})+"\n")
    log = (folder/"ros/bt_navigator.log").read_text()
    assert "Goal canceled" in log and "[ERROR]" not in log and "[FATAL]" not in log
    assert "Cancellation was successful" in (folder/"ros/controller_server.log").read_text()


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        sys.exit("Run under local_dds.py with a fresh output folder")
    compare(Path(sys.argv[1]).resolve())
