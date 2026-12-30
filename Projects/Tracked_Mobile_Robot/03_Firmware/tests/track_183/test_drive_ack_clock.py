"""Offline DV1 replay. Simulated arrival ticks and HAL calls, no board access."""

import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import pytest

# Imported pytest fixtures are requested by parameter name.
# ruff: noqa: F811
from test_drive_mailbox import feedback, frame
from test_track183 import boards, bridge, c25, driver, gate, profile  # noqa: F401
from test_manual import driver as native_driver  # noqa: F401

TESTS = Path(__file__).resolve().parents[1]
LOG = TESTS.parents[1] / "assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_02"


@pytest.fixture(scope="module")
def frames():
    with ZipFile(LOG / "capture.zip") as z:
        trial = json.loads(z.read("drive/trial-420450816-447478855-2678143566.json"))
    # Adapt only the wire IDs, offer and CRC to the simulated board handshake.
    result = []
    for event in trial["events"]:
        if event.get("dv1") not in ("BEGIN", "SET"):
            continue
        words = event["wire"].split(",")[:-1]
        assert frame(",".join(words)) == event["wire"]
        words[3:5] = ["00000063", "0000000B"]
        words[6] = f"{72 + len(result):08X}"
        if not result:
            words[7] = "00000002"
        result.append(frame(",".join(words)))
    assert len(result) == 16
    return result


def through_14(stm, frames, busy=25, *, fail=False):
    # STM clock minus 87042. TEL gives BEGIN, 2,3,5,6,8,10,11,12,14.
    # Other arrivals are modeled. SET13 at 1202 yields the old 63 ms bound.
    ticks = [374, 432, 489, 550, 609, 669, 733, 802, 865, 930, 993, 1062, 1140, 1202, 1274]
    ops = dict(zip(ticks, frames[:15], strict=True))
    ops[1199] = "["  # keep the next TEL in flight
    ops[1200 + busy] = "%"
    replies = []
    for t in sorted(set(range(315, 1301, 5)) | set(ops)):
        if not t % 5:
            replies += feedback(stm(t, ("#" if not t % 100 else ".") + "1,1"))
        if t in ops:
            sent = feedback(stm(t, ops[t]))
            if t == 1202:
                assert not sent
            if t == 1200 + busy and fail:
                assert not sent and stm.status[1:4] == ["0", "0", "0"]
                return
            if t == 1200 + busy:
                assert len(sent) == 1 and ",A," in sent[0] and ",0000000F,0000000D," in sent[0]
            replies += sent
        if t >= ticks[0]:
            assert stm.status[1] == "1", (t, stm.status, replies[-2:])
    assert stm.status[5] == "1000"
    assert ",00000010,0000000E,0000000A,ACCEPTED,NONE," in replies[-2]
    assert ",00000011,0000000E,0000000E,APPLIED,NONE," in replies[-1]


@pytest.mark.parametrize("busy", [19, 20, 25])
@pytest.mark.parametrize("edge", ["recorded_gap", "last_valid", "expired", "missing", "stale"])
def test_next_target(boards, frames, busy, edge):
    stm, _ = boards
    through_14(stm, frames, busy)
    # Acknowledgment of 13 starts when TEL frees the UART. The APPLIED
    # event at 1300 must not reset the reference for SET15.
    budget = 117 - (1274 - (1200 + busy) + 2 - 20)
    assert budget == 61 + busy
    deadline = 1274 + budget
    when = dict(
        recorded_gap=1344, last_valid=deadline - 1, expired=deadline, missing=None, stale=1344
    )[edge]
    for t in range(1301, deadline + 1):
        if t == when:
            msg = frames[15]
            if edge == "stale":
                msg = frame(msg.rsplit(",", 1)[0].replace(",165,", ",024,"))
                assert msg != frames[15]
            rows = stm(t, msg)
        else:
            rows = stm(t)
        if t < deadline:
            assert stm.status[1] == "1", (t, stm.status)
        if t == when and edge in ("recorded_gap", "last_valid"):
            assert any(",0000000F," in row and ",ACCEPTED,NONE," in row for row in feedback(rows))
    if edge in ("recorded_gap", "last_valid"):
        assert stm.status[1] == "1" and all(int(x) for x in stm.status[2:4])
    else:
        assert stm.status[1:] == ["0", "0", "0", "target_expired", "1000", str(deadline)]
        assert any(",OUTPUT_OFF,TARGET_EXPIRED," in row for row in feedback(rows))


class TestHalFailure:
    @pytest.fixture(scope="class")
    def driver(self, native_driver, profile, tmp_path_factory):
        # Inject only into this test's copy of the fake HAL and its caller.
        root = native_driver.parent
        tmp = tmp_path_factory.mktemp("failed_ack")
        hal = (root / "ground_hal.c").read_text()
        hook = "strncat(uart, (const char *)p, n);"
        assert hal.count(hook) == 1
        hal = hal.replace(
            hook,
            """
            if (ms == 1225 && n > 9 && !memcmp(p, "FEEDBACK,", 9)) return HAL_BUSY;
        """
            + hook,
        )
        (tmp / "ground_hal.c").write_text(hal)
        main = (TESTS / "ground_pi_179/stm.c").read_text()
        hook = "fputs(uart,stdout);"
        assert main.count(hook) == 1
        main = main.replace(
            hook,
            """
            if (ms == 1202 || (ms == 1225 && *op == '%')) {
                assert(dv.ack.report.accepted_seq == 12 && dv.ack_tx_ms == 1140);
                assert(dv.reply.report.accepted_seq == 13);
                assert(!!s_tx_fault == (ms == 1225));
            }
        """
            + hook,
        )
        src = tmp / "attempt.c"
        src.write_text(main)
        exe = tmp / "attempt"
        subprocess.run(
            [
                *c25.FLAGS,
                profile.flag,
                "-I",
                root,
                "-I",
                TESTS,
                "-I",
                TESTS / "k1_voltage_c24",
                "-I",
                c25.CORE / "Src",
                src,
                c25.CORE / "Src/k1_voltage.c",
                "-o",
                exe,
            ],
            check=True,
            timeout=30,
        )
        return exe

    def test_busy_does_not_commit_ack(self, boards, frames):
        stm, _ = boards
        through_14(stm, frames, fail=True)
        for t, op in [(1274, frames[14]), (1344, frames[15])]:
            assert not feedback(stm(t, op))
            assert stm.status[1:4] == ["0", "0", "0"]


def test_valid_refresh_reaches_time_limit(boards, frames):
    """Replay through 15, then model a responsive 50 ms source until 2 s."""
    stm, _ = boards
    through_14(stm, frames, 25)
    replies = []
    by_tick = {t: seq for seq, t in enumerate(range(1344, 3000, 50), 15)}
    ref = frames[15].split(",")[11]
    for t in sorted(set(range(1305, 3451, 5)) | set(by_tick)):
        if t in by_tick:
            seq = by_tick[t]
            words = frames[15].split(",")[:-1]
            if seq > 15:
                words[6:8] = [f"{72 + seq:08X}", f"{seq:08X}"]
                words[11:13] = [ref, "028"]  # 50 ms minus 20 ms round trip and 2 ms margin
            (ack,) = feedback(stm(t, frame(",".join(words))))
            fields = ack.split(",")
            assert fields[7] == "A" and fields[10] == f"{seq:08X}"
            assert fields[12:14] == ["ACCEPTED", "NONE"]
            ref = fields[9]
        else:
            replies += feedback(stm(t, ("#" if t % 100 == 0 else ".") + "1,1"))
        if t < 3000:
            assert int(stm.status[2]) > 0 > int(stm.status[3]), (t, stm.status)
        else:
            assert stm.status[2:4] == ["0", "0"]
    assert stm.status[5:] == ["1000", "3000"]
    assert any(",OUTPUT_OFF,TIME_LIMIT," in r for r in replies)
    assert any(",STOPPED,TIME_LIMIT," in r for r in replies)
