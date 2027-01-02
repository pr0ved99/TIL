"""Replay recorded ESP input against the native C hosts. No topic or socket."""
from collections import Counter
import gzip
import json
import os
from pathlib import Path

import pytest

from test_nav2_session import FIRST, MS, NativeSession, boards, bridge, driver, gate, old, profile

ARCHIVE = Path(__file__).resolve().parents[3]/"assets/logs/sensor_design/2027-01-02_nav2_heading/runs"
PHASES = "IDLE SEL ARM ZERO REST RUN COAST DONE".split()


class Replay(NativeSession):
    def __init__(self, pair, original):
        super().__init__(pair)
        self.original = original
        self.rows = {row[0]: row for row in original["ws"]}
        self.transitions = []

    def receive(self, view):
        t = self.tick-FIRST
        if view["kind"] == "pv_ack":
            return self.pc.receive(view, t*MS)
        frame, now = None, t*MS
        if t in self.rows:
            _, frame, _, _, src = self.rows[t]
            # Match the rounded age from the sender's original SET.
            now = src[0] + int(frame.rsplit("age=", 1)[1])*MS
        actual = self.pc.receive(view, now)
        assert actual == frame
        return actual

    def replay(self):
        original = self.original
        self.esp(FIRST+549, "^")
        idle = old.snapshot(self.esp, FIRST+550, 2)
        self.transmit(self.pc.start(original["goal"], idle, original["accepted_ns"]))
        while self.tick-FIRST <= original["views"][-1][0]+650:
            ms = self.tick-FIRST
            if ms and ms in self.rows:
                ns, values = self.rows[ms][4]
                assert self.pc.offer(self.pc.goal, ns, values)
            self.step()
            phase = PHASES[int(self.stm.status[0])]
            if not self.transitions or phase != self.transitions[-1][1]:
                self.transitions.append([ms, phase])
        for field in ("ws", "uart", "feedback", "pwm", "views", "stm_stop"):
            assert json.loads(json.dumps(self.log[field])) == original[field], field
        assert self.pwm == (0, 0)
        t0 = self.log["pwm"][-1][0]
        off = self.log["stm_stop"][0]
        tail = [[t, p] for t, p in self.transitions if t0 <= t < off]
        assert tail and tail[0] == [t0, "ZERO"] and all(p in ("ZERO", "REST") for _, p in tail)
        spent = Counter()
        for (t, phase), (end, _) in zip(tail, tail[1:]+[[off, "OFF"]]):
            spent[phase] += end-t
            if phase == "REST":
                assert end-t <= 400
        return dict(transitions=tail, ms=spent, off=off, restarts=sum(p == "ZERO" for _, p in tail)-1,
                    terminal=self.log["views"][-1], observer=self.log.get("after_close"))


@pytest.mark.parametrize("name", [f"p{angle:02}_{n}" for angle in (10, 5) for n in (2, 1, 3)])
def test_reversal(boards, name):
    with gzip.open(ARCHIVE/(name+".json.gz")) as stream:
        original = json.load(stream)
    host = Replay(boards, original)
    result = host.replay()
    assert host.pc.limit_confirmed and not host.pc.returned
    assert result["observer"][1]["owner"] == 0
    if folder := os.environ.get("TMR_HEADING_REPLAY"):
        (Path(folder)/(name+".json")).write_text(json.dumps(result, indent=2)+"\n")
    print(name, result["ms"], result["restarts"])
