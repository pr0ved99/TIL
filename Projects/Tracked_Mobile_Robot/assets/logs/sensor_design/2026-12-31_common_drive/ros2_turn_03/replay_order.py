"""Offline comparison for 2026-12-31 turn 03. Run explicitly with pytest."""
from pathlib import Path
import subprocess
import sys

import pytest

TESTS = Path(__file__).resolve().parents[5] / "03_Firmware/tests"
sys.path.insert(0, str(TESTS / "track_183"))
from test_drive_runtime import exercise  # noqa: E402
from test_track183 import (  # noqa: E402, F401
    boards, bridge, c25, gate, profile, driver as native_driver,
)

# Only a temporary host translation unit changes. Do not write into Core/Src.
@pytest.fixture(scope="module", params=["installed", "off_first"])
def driver(request, native_driver, profile):
    root = native_driver.parent
    core = c25.CORE / "Src"
    src = subprocess.check_output(
        ["git", "show", "fc72ae02:./uart_mvp_protocol.c"], cwd=core, text=True
    )
    if request.param == "off_first":
        declaration = "static bool dv_feedback_pending(void);"
        condition = "dv_feedback_pending() && !s_line_len && !ring_buffer_available(&s_rx_rb)"
        assert src.count(declaration) == src.count(condition) == 1
        src = src.replace(declaration, declaration + "\nstatic bool test_off(void);")
        src = src.replace(condition, "dv_feedback_pending() && "
                          "(test_off() || (!s_line_len && !ring_buffer_available(&s_rx_rb)))")
        src += """
static bool test_off(void)
{
    return dv.ending && dv.reply.report.state == DRIVE_REPLY_OUTPUT_OFF &&
           dv.reply.report.end_reason != DRIVE_END_NONE;
}
"""
    (root / "uart_mvp_protocol.c").write_text(src)
    exe = root / request.param
    subprocess.run(
        [*c25.FLAGS, profile.flag, "-I", root, "-I", TESTS, "-I", TESTS / "k1_voltage_c24",
         "-I", core, TESTS / "ground_pi_179/stm.c", core / "k1_voltage.c", "-o", exe],
        check=True, timeout=30,
    )
    return exe


@pytest.mark.parametrize("case", ["normal", "off_10ms_later", "split_set"])
def test_order(boards, driver, case):
    stm, esp = boards
    arrivals = []
    delayed = []

    class Edge:
        last = ""

        @property
        def status(self):
            return stm.status

        def __call__(self, tick, op):
            if case == "split_set":
                # Use one valid request from this session, with its original CRC.
                # Only its simulated arrival changes. PWM expires at 2900.
                if tick == 2855 and op.startswith("SET,"):
                    self.last = op
                    return []
                if tick == 2900 and op.startswith("#"):
                    assert self.last.startswith("SET,DV1,")
                    assert not stm(2899, ":[" + self.last[:4])
                if tick == 2905 and op.startswith("."):
                    return stm(2904, ":" + self.last[4:]) + stm(tick, op)
                if tick == 2910 and op.startswith("."):
                    return stm(tick, "%") + stm(tick, op)
            return stm(tick, op)

    def deliver(ms, line=""):
        # Separate the order-only comparison from the STM RX experiment.
        if case == "off_10ms_later" and ",OUTPUT_OFF," in line:
            delayed.append((ms + 10, line))
            return []
        out = []
        if delayed and ms >= delayed[0][0]:
            arrivals.append(("OFF", ms))
            out += esp(ms, delayed.pop()[1])
        if ",OUTPUT_OFF," in line:
            arrivals.append(("OFF", ms))
        if line.startswith("TEL,t_ms=2900,state=DISARMED,"):
            arrivals.append(("TEL", ms))
        return out + esp(ms, line)

    trace, _, states, _, _ = exercise(
        (Edge(), deliver), who=2, seconds=2, period=50, release=5000,
        command=lambda _: (500, -500),
    )
    active = [(t, l, r) for t, l, r in trace if l or r]
    assert [t for t, _, _ in active] == list(range(900, 2900, 5))
    assert all(0 < l <= 180 and -180 <= r < 0 for _, l, r in active)
    assert stm.status[2:4] == ["0", "0"] and not delayed
    failed = case == "off_10ms_later" or (case == "split_set" and driver.name == "installed")
    assert [key for key, _ in arrivals] == (["TEL", "OFF"] if failed else ["OFF", "TEL"])
    if failed:
        assert arrivals[1][1] - arrivals[0][1] == 10
    observed = tuple(states[-1][k] for k in ("phase", "state", "reason"))
    expected = (("LINK_UNCONFIRMED", "OUTPUT_OFF", "link_inputs") if failed
                else ("LINK_OK", "STOPPED", "TIME_LIMIT"))
    assert observed == expected
    print(driver.name, case, arrivals, observed)
