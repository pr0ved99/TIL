"""PC native boards driven by the same executor for deterministic and ROS tests."""
from collections import deque
import os
from pathlib import Path
import time

import pytest

from test_track183 import boards, bridge, driver, gate, old, profile  # noqa: F401
from test_nav2_session import FIRST, MS, NativeSession
from nav2_input import Nav2Input
from nav2_motion import Motion
from nav2_sensors import Nav2Sensors


class MotionHost(NativeSession):
    def __init__(self, pair, *, clock=time.time_ns, steady=time.monotonic_ns):
        super().__init__(pair)
        self.clock, self.steady = clock, steady
        self.acks = deque()
        sensors = Nav2Sensors(clock, steady=steady)
        self.adapter = Nav2Input(self.pc.drive.plan, sensors=sensors, clock=clock)
        self.pc = self.adapter.pc
        self.motion = Motion(self.adapter, self.write, steady=steady)
        self.log.update(events=[], states=[])

    def write(self, frame):
        self.log["events"].append([self.clock(), self.adapter.latest,
                                   dict(self.adapter.sensors.stamps)])
        self.acks.append(self.write_frame(frame, self.source))

    def start(self, handle):
        self.start_ns = self.steady()
        self.esp(FIRST+549, "^")
        idle = old.snapshot(self.esp, FIRST+550, 2)
        self.log["idle"] = idle
        self.source = None
        self.motion.start(handle, idle)
        self.log.update(goal=self.pc.goal, accepted_ns=self.adapter.started)
        self.poll()

    def receive(self, view):
        self.source = self.pc.pending
        self.motion.poll(view)
        self.source = None
        self.log["states"].append([self.tick-FIRST, view["state"], view["accepted"],
                                   view["applied"], *view["counts"]])

    def poll(self, *, cancel=False):
        if self.start_ns is None:
            return
        self.motion.poll(cancel=cancel)
        while self.tick-FIRST <= (self.steady()-self.start_ns)//MS:
            while self.acks:
                self.motion.poll(self.acks.popleft())
            self.step()


@pytest.mark.skipif(not os.getenv("TMR_ROOM_MOTION_DIR"), reason="requires isolated ROS 2")
def test_motion_room02(boards):
    from room_motion import run
    case = os.environ["TMR_ROOM_MOTION_CASE"]
    out = Path(os.environ["TMR_ROOM_MOTION_DIR"]).resolve()/case
    host = MotionHost(boards)
    offset = int(os.getenv("TMR_ROOM_YAW_OFFSET_DEG", "0"))
    run(host, case, out, yaw_offset_deg=offset)
    assert host.motion.complete and host.pc.returned
    if case in ("cancel", "loss"):
        assert host.motion.outcome == "canceled" and host.motion.cancel_rpc is not None
        assert host.pc.cause == ("cancel" if case == "cancel" else "scan_stale")
    else:
        assert host.motion.arrived, (host.log["result"], host.log["error_m"])
    assert host.log["after_close"][1]["owner"] == 0
    assert host.pwm == (0, 0)
