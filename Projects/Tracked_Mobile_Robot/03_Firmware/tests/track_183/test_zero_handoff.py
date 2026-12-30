"""Browser time limit -> socket close -> zero-only ROS owner, no hardware."""

import pytest

from test_drive_runtime import exercise
from test_track183 import boards, bridge, driver, gate, old, profile  # noqa: F401 - pytest fixtures
from ros2_zero import PLAN, ZERO, ZeroOnly


def test_carpet_then_zero(boards):  # noqa: F811 - same fixtures as the DV1 runtime tests
    stm, esp = boards
    _, _, states, _, end = exercise(
        boards, seconds=2, period=50, release=5000, command=lambda _: (500, -500)
    )
    final = states[-1]
    assert (final["phase"], final["reason"], final["state"]) == ("LINK_OK", "TIME_LIMIT", "STOPPED")
    assert stm(end + 1, "?")[0].startswith("TRK183,")
    esp(end + 552, "!")
    esp(end + 553, "^")
    zero = ZeroOnly((final["boot"], final["stm"]), final["control"], final["session"])
    replies, pending, frames, sent = [], [], [], []
    for t in range(end + 5, end + 2100, 5):
        now = t + 550
        outgoing = []
        if t % 50 == 0:
            x = old.snapshot(esp, now, 2)
            if x.get("k44") or zero.drive.q:
                line = zero.update(x, (t * 10**6, ZERO), t * 10**6)
                if line:
                    frames.append(zero.validate(line))
                    resp = esp(now, line)
                    assert "WS 1" in resp
                    outgoing += resp
                    zero.update(
                        dict(kind="pv_ack", boot=99, session=2, q=len(frames), accepted=True), None, 0
                    )
                if zero.drive.finished:
                    break
        for line in replies:
            outgoing += esp(now, line)
        outgoing += esp(now)
        replies = stm(t, "#" if t % 100 == 0 else ".")
        for line in pending:
            replies += stm(t, line)
        pending = [s for s in outgoing if not s.startswith("WS ")]
        sent.extend(pending)
        assert stm.status[2:4] == ["0", "0"]
    assert zero.drive.finished and x["phase"] == "LINK_OK" and x["reason"] == "RELEASE", (
        x,
        frames,
        sent,
    )
    assert x["control"] == 2 and len(frames) == 3 and frames[0].endswith(PLAN)
    assert [s.split(",")[0] for s in sent if ",DV1," in s] == ["BEGIN", "SET", "END"]
    assert any(s.startswith("SET,DV1,R,") and ",+0000,+0000," in s for s in sent), sent
    print(
        "control",
        final["control"],
        "->",
        x["control"],
        "zero",
        x["accepted"],
        x["applied"],
        x["reason"],
        x["state"],
        x["phase"],
        x["still"],
    )


def test_zero_guard():
    z = ZeroOnly((99, 100), 1, 1)
    z.drive.boot, z.drive.ws, z.drive.q = 99, 2, 2
    line = "BV,DV1_SET,b=99,s=2,q=2,k=11,sel=1,l=0,r=0,age=1"
    assert z.validate(line) == line
    for bad in [
        line.replace("l=0", "l=-1"),
        line.replace("r=0", "r=1"),
        line + "\n",
        line.replace("s=2", "s=3"),
    ]:
        with pytest.raises(ValueError):
            z.validate(bad)


@pytest.mark.parametrize(
    "diff",
    [
        dict(boot=2),
        dict(stm=3),
        dict(session=1),
        dict(lc=10),
        dict(fresh=False),
        dict(phase="LINK"),
        dict(owner=1),
    ],
)
def test_reject_before_open(diff):
    z = ZeroOnly((99, 100), 1, 1)
    x = dict(
        kind="pv_state",
        boot=99,
        stm=100,
        session=2,
        phase="WAIT",
        owner=0,
        dv1=True,
        drive=True,
        fresh=True,
        k44=7,
        left=0,
        right=0,
        lc=0,
        rc=0,
    )
    with pytest.raises(ValueError):
        z.update(dict(x, **diff), (100, ZERO), 100)
    with pytest.raises(ValueError):
        z.update(x, (100, (0.0, 0.0, 0.0, 0.0, 0.0, -0.39)), 100)
    assert not z.drive.q
