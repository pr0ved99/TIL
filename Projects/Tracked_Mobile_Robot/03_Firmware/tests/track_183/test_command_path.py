"""PC only. Keep the ROOM-02 normal UART path distinct from TRK183 control."""
import csv
from pathlib import Path
import subprocess

import pytest

from test_track183 import boards, bridge, c25, driver, gate, old, profile, run, speed_plan, value

ROOT = Path(__file__).resolve().parents[3]


def test_room02_uart_after_pairing(boards):
    stm, _ = boards
    # The paired, disarmed fixture has a valid supply and no estop latch.
    for t, request, expected in (
        (320, "ARM,seq=72", "ERR,seq=72,type=ARM,code=SENSOR_LINK_ONLY"),
        (330, "CMD,seq=73,vx_mmps=80,w_mradps=0,timeout_ms=300",
         "ERR,seq=73,type=CMD,code=SENSOR_LINK_ONLY"),
        (340, "DISARM,seq=74", "ACK,seq=74,type=DISARM"),
    ):
        reply, = stm(t, request)
        assert reply.startswith(expected + ","), reply
        assert stm.status[2:4] == ["0", "0"]


class CutUART:
    """Interrupt both wire directions while the STM clock and sensors keep running."""

    def __init__(self, stm):
        self.stm = stm
        self.last_rx = None

    @property
    def status(self):
        return self.stm.status

    def __call__(self, t, line):
        # '#' and '.' advance local measurements. '?' reads the local USB log.
        if line == "?":
            return self.stm(t, line)
        if line.startswith(("#", ".")):
            feedback = self.stm(t, line)
            return feedback if t < 900 else []
        if t >= 900:
            return []  # Includes the ESP's emergency cancel byte and DISARM.
        self.last_rx = t
        return self.stm(t, line)


@pytest.mark.parametrize("fault,esp_reason,confirmed", [
    ("", "released", True),
    ("expire", "hold_timeout", True),
    ("drop", "ack_timeout", True),
    ("stop_ack", "released", False),
    ("uart", "link_inputs", False),
])
def test_trk183_interrupted_forward(boards, fault, esp_reason, confirmed):
    stm, esp = boards
    if fault == "uart":
        stm = CutUART(stm)
    plan = value(dirs="FF", goals=(90, 90), cap=(90, 90), seconds=2)
    state, pwm, writes, row = run((stm, esp), plan, fault=fault, stop=1900)
    log = dict(field.split("=", 1) for field in row.strip().split(",")[1:])
    on, off = int(log["on"]), int(log["off"])
    assert {(left, right) for _, left, right in pwm} == {(90, 90)}
    assert on < 900 <= off < on + 2000
    assert pwm[-1][0] < off <= pwm[-1][0] + 5
    assert writes.count(old.STOP) == 1
    assert state["reason"] == esp_reason
    assert log["reason"] == ("lease" if fault == "uart" else "cancel")
    if fault == "uart":
        # Firmware measures from the last accepted request, not the cut at 900.
        assert 300 <= off - stm.last_rx < 305
    elif fault == "expire":
        assert 200 <= off - 800 <= 210  # Last browser HOLD at 800 ms.
    elif fault == "drop":
        assert off < 1200  # ESP notices the missing ECHO before the STM lease lapses.
    else:
        assert 1900 <= off <= 1910  # Explicit RELEASE.
    proof = state["proof47"]
    if confirmed:
        assert state["phase"] == "LINK_ABORTED" and proof["stage"] == 3
        assert off <= proof["ack"] < proof["first"] < proof["second"]
    else:
        assert state["phase"] == "LINK_UNCONFIRMED" and proof["stage"] == 1
        assert proof["ack"] == proof["first"] == proof["second"] == 0


def test_room02_forward_targets_against_live_change_rule(tmp_path):
    """Compare each adjacent pair independently. No real or simulated drive."""
    source = ROOT / "assets/logs/sensor_design/2026-12-20_sensor_link_112/commands.csv"
    with source.open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 172 and all(r["case"] == "arrive" for r in rows)
    # Round the existing 500 CPS ratio-limited candidate to TRK183's 10 CPS grid.
    goals = [tuple((int(r["goal_" + side]) + 5) // 10 * 10 for side in "LR") for r in rows]
    frames = [speed_plan("I", pair, dirs="FF") for pair in goals]
    program = tmp_path / "check_changes"
    subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-DTMR_TRACK183_ENABLED=1",
                    "-I", ROOT / "03_Firmware/shared", "-x", "c", "-", "-o", program],
                   text=True, check=True, input=r"""
#include "track_control_config.h"
int main(void) {
    track_control_plan_t prev = {0}, cur;
    char line[TRK_LEN + 2];
    while (fgets(line, sizeof line, stdin)) {
        if (!trk_decode(line, strcspn(line, "\n"), &cur)) return 1;
        if (prev.mode) puts(trk_change_ok(&prev, &cur) ? "ok" : "reject");
        prev = cur;
    }
    return 0;
}
""")
    result = subprocess.run([program], input="\n".join(frames) + "\n",
                            text=True, capture_output=True, check=True)
    changes = result.stdout.splitlines()
    assert goals[:2] == [(390, 420), (490, 500)] and changes[0] == "reject"
    assert len(changes) == 171 and changes.count("reject") == 14
    assert sum(a != b for a, b in zip(goals, goals[1:])) == 70
