"""First DV1 TEL between encoder reads. Real UART logic, PC-only synthetic clocks."""

import pytest

# Imported pytest fixtures are requested by parameter name.
# ruff: noqa: F811
from test_track183 import boards, bridge, driver, gate, old, profile  # noqa: F401
from test_zero_handoff import PLAN
from wifi183 import History


def begin_edge(boards, who, *, before=True, fresh=False):
    """STM 25929/25932/25934 -> 395/398/400, ESP 23964/23987/23999 -> 904/927/939."""
    stm, esp = boards
    for i in range(315, 400, 5):
        assert not stm(i, ".")
    if who == 2:
        esp(900, "^")
    ticket = old.snapshot(esp, 901, who)["k44"]
    accept, begin = esp(904, f"BV,DV1_RUN,b=99,s={who},q=1,k={ticket},v={PLAN}")
    assert accept == "WS 1" and begin.startswith("BEGIN,DV1,")
    # Host ':' advances the UART task without inventing an encoder read.
    (ack,) = stm(398, (":" if before else "") + begin)
    assert ",A," in ack and not esp(927, ack)
    view = old.snapshot(esp, 939, who)
    assert view["phase"] == "LINK" and view["k44"] and view["owner"] == who
    request = f"BV,DV1_SET,b=99,s={who},q=2,k={view['k44']},sel=1,l=500,r=-500"
    if who == 2:
        request += ",age=1"
    out = stm(400, "#" if fresh else ":#")
    assert stm.status[1:4] == ["1", "0", "0"]
    assert any(s.startswith("K1,") and "state=BOTH_HIGH" in s for s in out)
    return (
        request,
        [s for s in out if s.startswith("TEL,")],
        next(s for s in out if s.startswith("K1,")),
    )


def decision(esp, now):
    h = History()
    while True:
        rows = esp(now, "@" + h.url.split("?")[1])
        if not h.accept("\n".join(rows) + "\n", "mock"):
            break
    assert not h.errors and not h.missing
    (trial,) = h.trials.values()
    return trial["dv1_ws_set"]["decision"]


@pytest.mark.parametrize("who", [1, 2], ids=["browser", "ros2"])
@pytest.mark.parametrize("sample", [400, 401, 405, 417])
def test_first_tagged_tel(boards, who, sample):
    stm, esp = boards
    request, lines, _ = begin_edge(
        boards, who, before=sample < 417, fresh=sample == 400
    )
    if sample > 400:
        assert not lines
        assert not stm(sample - 1, ":.")
        lines = stm(sample, ".")
    (tel,) = [s for s in lines if s.startswith("TEL,")]
    assert f"t_ms={sample},state=ARMED" in tel and f"encoder_t_ms={sample}," in tel
    assert "encoder_arm_valid=1,encoder_arm_seq=73," in tel
    assert not esp(960, tel)
    accepted, frame = esp(963, request)
    assert (
        accepted == "WS 1" and frame.startswith("SET,DV1,") and ",+0500,-0500," in frame
    )
    assert decision(esp, 964) == "accepted"
    assert stm.status[2:4] == ["0", "0"]
    for t in range(sample + 1, sample + 101):
        rows = stm(t, "#" if t == 500 else frame if t == 445 else ".")
        if t == 445:
            assert any(",ACCEPTED,NONE," in s for s in rows)
        assert sum(s.startswith("TEL,") for s in rows) == int(t == sample + 100)
        assert stm.status[1:4] == ["1", "0", "0"]


@pytest.mark.parametrize(
    "fault,reason",
    [(":!", "estop"), (":$", "cancel"), ("n", "encoder"), (":v", "voltage")],
)
def test_pending_tel_does_not_block_stop(boards, fault, reason):
    stm, _ = boards
    _, lines, _ = begin_edge(boards, 2)
    assert not lines
    reply = stm(401, fault)
    assert stm.status[1:5] == ["0", "0", "0", reason]
    assert any(",OUTPUT_OFF," in line for line in reply)
    assert any(
        line.startswith("TEL,") and ",state=ARMED," not in line for line in reply
    )


def test_missing_sample_still_trips_at_20ms(boards):
    stm, _ = boards
    _, lines, _ = begin_edge(boards, 2, before=False)
    assert not lines
    for t in range(401, 418):
        assert not stm(t, ":.")
        assert stm.status[1:4] == ["1", "0", "0"]
    stopped = stm(418, ":.")
    assert stm.status[1:5] == ["0", "0", "0", "encoder_arm"]
    assert any(",OUTPUT_OFF,FAULT," in line for line in stopped)
    assert any(
        line.startswith("TEL,") and ",state=ARMED," not in line for line in stopped
    )


def test_ros_turn_first_set_crosses_delayed_tel(boards):
    """Receive the first SET before the valid TEL reaches ESP. Run through STOPPED."""
    stm, esp = boards
    request, lines, k1 = begin_edge(boards, 2)
    assert not lines
    accepted, pending = esp(963, request)
    assert accepted == "WS 1" and pending.startswith("SET,DV1,R,")
    (tel,) = stm(405, ".")
    assert "encoder_arm_valid=1,encoder_arm_seq=73," in tel
    assert not esp(965, tel) and not esp(966, k1)
    q = 2
    moving = []
    for t in range(410, 4000, 5):
        now = t + 560
        if t % 50 == 0:
            view = old.snapshot(esp, now, 2)
            if view["phase"] == "LINK_OK":
                assert view["state"] == "STOPPED" and view["reason"] == "TIME_LIMIT"
                assert view["still"][1] - view["still"][0] == 100
                break
            assert view["phase"] in ("LINK", "LINK_STOP"), view
            if view["k44"]:
                q += 1
                req = f"BV,DV1_SET,b=99,s=2,q={q},k={view['k44']},sel=1,l=500,r=-500,age=1"
                assert not pending
                sent = esp(now, req)
                assert len(sent) == 2, (t, req, sent, view, stm.status)
                accepted, pending = sent
                assert accepted == "WS 1"
        rows = stm(t, ("#" if t % 100 == 0 else ".") + "1,1")
        # The first SET includes 34 ms of ESP hold. Model its STM arrival
        # 47 ms after BEGIN, matching the earlier single-SET comparison.
        if pending and t >= 445:
            rows += stm(t, pending)
            pending = None
        for line in rows:
            for echo in esp(now, line):
                assert echo.startswith("E41,TRK183,") and stm.status[1:4] == [
                    "0",
                    "0",
                    "0",
                ]
                stm(t + 1, echo)
        left, right = map(int, stm.status[2:4])
        if left or right:
            assert 0 < left <= 180 and -180 <= right < 0
            moving.append(t)
    else:
        pytest.fail(f"No confirmed stop: {view}, {stm.status}")
    assert moving and moving == list(range(moving[0], moving[0] + 2000, 5))
    assert stm.status[2:4] == ["0", "0"]
