"""PC native boards driven by the same executor for deterministic and ROS tests."""
from collections import deque
import json
import math
import os
from pathlib import Path
import time

import pytest

from test_track183 import boards, bridge, driver, gate, old, profile  # noqa: F401
from test_nav2_session import FIRST, MS, NativeSession
from nav2_input import Nav2Input
from nav2_motion import Motion
from nav2_sensors import Nav2Sensors


def carpet_gains():
    """Stress envelope from the last second of each fixed 500 CPS run."""
    log = Path(__file__).resolve().parents[3]/"assets/logs/sensor_design"
    rows = json.loads((log/"2027-01-02_common_drive/straight_stop/summary.json").read_text())
    return {row["direction_sign"]: [x/500 for x in row["late_mean_cps"]] for row in rows}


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
        self.gains = None

    def applied_pair(self):
        # Change only the simulated encoder. CTRL, commanded CPS and PWM stay intact.
        pair = super().applied_pair()
        if self.gains is None:
            return pair
        return tuple(round(cps*self.gains[1 if cps > 0 else -1][i]) if cps else 0
                     for i, cps in enumerate(pair))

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


def test_carpet_only_scales_applied_motion():
    host = MotionHost((None, None))
    host.targets[1] = (500, -500)
    host.applied = 1
    host.pwm = (150, -150)
    assert host.applied_pair() == (500, -500)
    host.gains = carpet_gains()
    assert host.applied_pair() == (629, -631)
    host.targets[2] = (-500, 500)
    assert host.applied_pair() == (629, -631)
    host.applied = 2
    assert host.applied_pair() == (0, 0)
    host.pwm = (-150, 150)
    assert host.applied_pair() == (-637, 620)
    host.pwm = (0, 0)
    assert host.applied_pair() == (0, 0)


@pytest.mark.skipif(not os.getenv("TMR_ROOM_MOTION_DIR"), reason="requires isolated ROS 2")
def test_motion_room02(boards):
    from room_motion import run
    case = os.environ["TMR_ROOM_MOTION_CASE"]
    out = Path(os.environ["TMR_ROOM_MOTION_DIR"]).resolve()/case
    host = MotionHost(boards)
    if mode := os.environ.get("TMR_ROOM_MOTION_GAIN"):
        assert mode == "carpet" and case == "pursuit45"
        host.gains = carpet_gains()
        host.log["gains"] = host.gains
    offset = int(os.getenv("TMR_ROOM_YAW_OFFSET_DEG", "0"))
    run(host, case, out, yaw_offset_deg=offset, cut=os.getenv("TMR_ROOM_MOTION_CUT"))
    assert host.motion.complete and host.pc.returned
    if interrupt := host.log["interrupt"]:
        assert host.motion.outcome == "canceled" and host.motion.cancel_rpc is not None
        assert host.pc.cause == ("cancel" if interrupt == "cancel" else interrupt+"_stale")
    else:
        assert host.motion.arrived, (host.log["result"], host.log["error_m"])
        if case == "pursuit45":
            yaw = host.log["model"][-1][5] - math.radians(host.log["target"][2])
            assert host.log["error_m"] <= .030 and abs(math.remainder(yaw, math.tau)) <= .12
    assert host.log["after_close"][1]["owner"] == 0
    assert host.pwm == (0, 0)
