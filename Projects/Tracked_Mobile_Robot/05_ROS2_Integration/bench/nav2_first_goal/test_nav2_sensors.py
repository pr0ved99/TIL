"""Sensor loss while the Nav2 action, velocity writer and DV1 peer remain alive."""
import json

import pytest

from nav2_input import Nav2Input, NS_PER_MS
from nav2_sensors import LIMIT_NS, Nav2Sensors
from test_nav2_input import ACK, LIVE, LOG, PLAN, READY, START, handle, twist

MS = NS_PER_MS


class Inputs:
    def __init__(self, *, missing=None, replay_tick_ns=0):
        self.source = self.steady = START
        self.sensors = Nav2Sensors(lambda: self.source, steady=lambda: self.steady,
                                   replay_tick_ns=replay_tick_ns)
        self.adapter = Nav2Input(PLAN, sensors=self.sensors, clock=lambda: self.steady)
        self.advance(0, missing)

    def advance(self, elapsed, missing=None):
        self.source += elapsed
        self.steady += elapsed
        for name in LIMIT_NS:
            if name != missing:
                self.sensors.observe(name, self.source)

    def start(self):
        self.adapter.accepted(handle(), READY)
        assert self.adapter.poll(ACK) is None

    def offer(self):
        self.adapter.velocity(twist(), {"source_timestamp": self.steady})


@pytest.mark.parametrize("key", LIMIT_NS)
@pytest.mark.parametrize("fault", ["missing", "stale"])
def test_start_requires_all_fresh(key, fault):
    src = Inputs(missing=key if fault == "missing" else None)
    src.advance(LIMIT_NS[key]+1, key)
    with pytest.raises(ValueError, match=key+"_"+fault):
        src.start()
    assert src.adapter.pc.drive.q == 0


@pytest.mark.parametrize("key", LIMIT_NS)
def test_exact_boundary_then_latched_release_with_fresh_velocity(key):
    src = Inputs()
    src.start()
    x = src.adapter
    for step in (150*MS, LIMIT_NS[key]-150*MS):
        src.advance(step, key)
        src.offer()
        assert x.pc.pending and not x.reason
    # No new sensor callback or peer message. poll() must still close the session.
    src.source += 1
    src.steady += 1
    assert x.poll().startswith("BV,RELEASE,")
    assert x.pc.cause == key+"_stale" and x.pc.pending is None
    src.advance(10*MS)
    src.offer()
    assert x.poll(LIVE) is None and x.cancel() is None and not x.pc.returned


def test_update_between_polls_cannot_repair_gap_or_flush_with_ack():
    src = Inputs()
    src.start()
    x = src.adapter
    src.advance(100*MS, "scan")
    src.offer()
    assert x.poll(LIVE).startswith("BV,DV1_SET,")
    src.advance(150*MS, "scan")
    src.offer()
    assert x.pc.pending
    src.source += 51*MS
    src.steady += 51*MS
    src.sensors.observe("scan", src.source)
    assert x.poll(dict(ACK, q=2)).endswith("q=3,sel=1")
    assert x.pc.cause == "scan_stale" and x.pc.pending is None
    assert x.poll(LIVE) is None and x.pc.drive.last_ack == 2


def test_paused_playback_repeats_and_reordering_do_not_renew():
    src = Inputs()
    src.start()
    src.steady += 150*MS
    src.offer()
    for key in LIMIT_NS:
        src.sensors.observe(key, START)
        src.sensors.observe(key, START-1)
        assert src.sensors.received[key] == START
    src.steady += 101*MS
    assert src.adapter.poll().startswith("BV,RELEASE,")
    assert src.adapter.pc.cause == "odom_stale"


@pytest.mark.parametrize("bad", [0, -1, False, None, START+1])
def test_bad_or_future_time_fails_closed(bad):
    src = Inputs()
    src.start()
    src.sensors.observe("imu", bad)
    assert src.adapter.poll(LIVE).startswith("BV,RELEASE,")
    assert src.adapter.pc.cause == "imu_invalid"


@pytest.mark.parametrize("clock", ["source", "steady"])
def test_clock_backwards(clock):
    src = Inputs()
    src.start()
    setattr(src, clock, START-1)
    assert src.sensors.check() == "sensor_clock"


def test_allow_one_replay_tick_only_and_reject_header_gap():
    src = Inputs(replay_tick_ns=10*MS)
    src.start()
    src.sensors.observe("scan", START+10*MS)
    assert src.sensors.check() is None
    src.sensors.observe("wheel", START+10*MS+1)
    assert src.sensors.check() == "wheel_invalid"
    src = Inputs(replay_tick_ns=10*MS)
    src.start()
    src.advance(245*MS, "imu")
    src.sensors.observe("imu", src.source+6*MS)
    assert src.sensors.check() == "imu_gap"


@pytest.mark.parametrize("key, count", [("scan", 4), ("odom", 3)])
def test_fixed_january_preview_after_loss(key, count):
    """Freeze one observed header and offer the same ten historical velocities."""
    doc = json.loads((LOG/"2027-01-02_room02_stationary/preview.json").read_text())
    src = Inputs(replay_tick_ns=10*MS)
    src.source = doc["accepted_at"]["playback_ns"]
    for name in LIMIT_NS:
        src.sensors.observe(name, doc["accepted_at"].get(name+"_ns", src.source))
    src.start()
    x = src.adapter
    frames = []
    for event in doc["sets"]:
        snapshot = event["observed_at"]
        src.source = snapshot["playback_ns"]
        src.steady = START + event["offset_ns"]
        for name in LIMIT_NS:
            if name != key:
                # The historical preview only recorded scan and odom headers.
                src.sensors.observe(name, snapshot.get(name+"_ns", src.source))
        x.velocity(twist((event["v"], 0., 0., 0., 0., event["w"])),
                   {"source_timestamp": src.steady})
        wire = x.poll(dict(LIVE, k44=x.pc.drive.q+2))
        if wire:
            frames.append(wire.split(",")[1])
            assert x.poll(dict(ACK, q=x.pc.drive.q)) is None
    assert frames == ["DV1_SET"]*count + ["RELEASE"]
    assert x.pc.cause == key+"_stale" and x.pc.pending is None
