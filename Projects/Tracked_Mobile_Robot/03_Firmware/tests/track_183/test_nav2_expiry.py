"""Reproduce one observed command expiry with a fake action and two native C processes."""
from concurrent.futures import Future
import gzip
import json
import os
from pathlib import Path
from types import SimpleNamespace as Obj
from uuid import UUID

from test_nav2_motion_host import MotionHost, MS, boards, bridge, driver, gate, old, profile
from nav2_sensors import LIMIT_NS

RUN = (Path(__file__).resolve().parents[3] / "assets/logs/sensor_design"
       / "2027-01-02_nav2_approach/runs/pursuit15-m10_3.json.gz")


def test_target_expiry_closes_without_restarting(boards):
    with gzip.open(RUN) as f:
        d = json.load(f)
    action, cancel = Future(), Future()
    handle = Obj(accepted=True, status=2, goal_id=Obj(uuid=UUID(d["goal"]).bytes),
                 get_result_async=lambda: action, cancel_goal_async=lambda: cancel)
    rows = {r[0]: r for r in d["ws"][1:]}
    now = d["accepted_ns"]
    # Step the boards in 5 ms increments, preserving the original per-SET
    # sample and age. Sensor freshness is synthetic, isolated from that delay.
    host = MotionHost(boards, clock=lambda: now, steady=lambda: (ms+1000)*MS)
    for ms in range(0, d["views"][-1][0]+655, 5):
        if ms in rows:
            _, frame, _, _, (stamp, values) = rows[ms]
            now = stamp + int(frame.rsplit("age=", 1)[1])*MS
        elif ms:
            now = max(now, d["accepted_ns"]+ms*MS)
        for sensor in LIMIT_NS:
            host.adapter.sensors.observe(sensor, now)
        if ms == 0:
            host.start(handle)
        else:
            if ms in rows:
                msg = Obj(linear=Obj(x=values[0], y=0., z=0.), angular=Obj(x=0., y=0., z=values[5]))
                host.adapter.velocity(msg, {"source_timestamp": stamp})
            host.poll()
            if host.motion.cancel_rpc and not cancel.done():
                cancel.set_result(Obj(return_code=0, goals_canceling=[handle]))
                action.set_result(Obj(status=5, result=Obj(error_code=0)))
    for k in ("ws", "uart", "feedback", "views", "pwm", "stm_stop"):
        assert json.loads(json.dumps(host.log[k])) == d[k], k
    assert host.motion.complete and not host.motion.arrived and host.motion.outcome == "controller_abort"
    assert host.pc.abort_reason == "TARGET_EXPIRED" and not host.pc.returned
    assert host.log["after_close"][1]["owner"] == 0 and host.pwm == (0, 0)
    if folder := os.environ.get("TMR_HEADING_REPLAY"):
        result = dict(terminal=host.log["views"][-1], observer=host.log["after_close"],
                      outcome=host.motion.outcome, frames=len(host.log["ws"]))
        (Path(folder)/"expiry.json").write_text(json.dumps(result, indent=2)+"\n")
