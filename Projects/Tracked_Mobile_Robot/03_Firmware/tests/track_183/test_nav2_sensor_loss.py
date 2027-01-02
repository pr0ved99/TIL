"""Exercise Nav2Input against the native STM32/ESP32 hosts on the PC only."""

import pytest

from test_track183 import boards, bridge, driver, gate, profile  # noqa: F401
from test_nav2_session import FIRST, MS, NativeSession
from nav2_input import Nav2Input
from nav2_sensors import LIMIT_NS, Nav2Sensors
from test_nav2_input import handle, twist


class SensorSession(NativeSession):
    """Deliver every state and acknowledgment through the real PC adapter."""

    def __init__(self, pair, fault=None):
        super().__init__(pair)
        self.clock = lambda: self.tick * MS
        self.sensors = Nav2Sensors(self.clock, steady=self.clock)
        self.adapter = Nav2Input(self.pc.drive.plan, sensors=self.sensors, clock=self.clock)
        self.pc = self.adapter.pc
        self.fault = fault
        self.intercepted = False

    def begin(self, goal, view):
        return self.adapter.accepted(handle(goal), view)

    def receive(self, view):
        if (self.fault == "lost_ack" and view.get("kind") == "pv_ack"
                and self.pc.release_q is not None and view["q"] == self.pc.release_q):
            self.intercepted = True
            return None
        if view.get("phase") == "LINK_OK":
            if self.fault == "no_stop":
                self.intercepted = True
                return None
            if self.fault == "moving":
                self.intercepted = True
                view = dict(view, lc=1)
        return self.adapter.poll(view)

    def exercise(self, missing):
        for key in LIMIT_NS:
            self.sensors.observe(key, self.clock())
        self.start("12345678123456781234567812345678")
        while self.tick - FIRST < 2400:
            elapsed = self.tick - FIRST
            if elapsed % 50 == 0:
                for key in LIMIT_NS:
                    if key != missing or not 1100 < elapsed < 1600:
                        self.sensors.observe(key, self.clock())
            if elapsed % 50 == 10:
                self.adapter.velocity(twist(), {"source_timestamp": self.clock()})
            self.transmit(self.adapter.poll())
            self.step()
            if elapsed == 1100:
                assert min(self.pwm) > 0
            if elapsed >= 1600:
                assert self.pwm == (0, 0)


@pytest.mark.parametrize("key", LIMIT_NS)
def test_sensor_expiry_releases_native_boards_once(boards, key):
    host = SensorSession(boards)
    host.exercise(key)
    frames = host.log["ws"]
    assert frames[0][1].startswith("BV,DV1_RUN,")
    assert all(row[1].startswith("BV,DV1_SET,") for row in frames[1:-1])
    assert frames[-1][1].startswith("BV,RELEASE,")
    assert frames[-1][0] == 1100 + LIMIT_NS[key]//MS + 5
    # PWM changes are recorded at every host tick. Require a single transition
    # to zero after RELEASE, even when sensors and velocities are both fresh again.
    stops = [row for row in host.log["pwm"] if row[0] >= frames[-1][0]]
    assert len(stops) == 1 and stops[0][1:] == [0, 0]
    assert host.pc.cause == key+"_stale" and host.pc.returned
    assert host.pc.pending is None and host.log["after_close"][1]["owner"] == 0
    assert host.pwm == (0, 0)


@pytest.mark.parametrize("fault", ["no_stop", "lost_ack", "moving"])
def test_incomplete_native_stop_cannot_confirm_return(boards, fault):
    host = SensorSession(boards, fault)
    if fault == "no_stop":
        host.exercise("scan")
    elif fault == "lost_ack":
        with pytest.raises(RuntimeError, match="unexpected session termination"):
            host.exercise("scan")
    else:
        with pytest.raises(ValueError, match="incomplete stop evidence"):
            host.exercise("scan")
    assert host.intercepted and not host.pc.returned and host.pc.cause == "scan_stale"
