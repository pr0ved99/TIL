"""Opt-in PC trace of the 2026-12-30 TX1 dispatcher, before DV1 integration.

Run this file explicitly with pytest -s. The fixture supplies both UART peers,
simulated clocks and RAM registers. No board or serial device is used.
"""
import binascii

import pytest

from test_track183 import boards, bridge, c25, driver, gate, old, profile, run, value


# Fixed wire example from drive_wire.md, independent of the host's TX1 session.
# The process fixture appends LF to each input.
SET = ("SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,"
       "+0492,+0500,00000002,061,E249")


@pytest.mark.parametrize("ending", ["", "\r"], ids=["LF", "CRLF"])
def test_idle_dispatch(boards, ending):
    stm, _ = boards
    assert len(SET) + 1 == 89
    assert binascii.crc_hqx(SET[:-5].encode("ascii"), 0xffff) == int(SET[-4:], 16)
    for t, request, expected in (
        (320, "PING,seq=72", "PONG,seq=72"),
        (330, SET, "ERR,seq=0,type=UNKNOWN,code=BAD_TYPE"),
    ):
        reply, = stm(t, request + ending)
        print(repr(ending + "\n"), request.split(",")[0], reply)
        assert reply == f"{expected},t_ms={t}"
        assert stm.status[1:4] == ["0", "0", "0"]


@pytest.mark.parametrize("mixed", [False, True], ids=["TX1", "TX1-with-SET"])
def test_trace(boards, mixed):
    stm, esp = boards
    starts = {}

    def trace(t, op):
        before = stm.status[:4]
        replies = stm(t, op)
        if op[0].isupper():
            name = op.split(",")[0]
            if name not in starts:
                starts[name] = t
                assert stm.status[1:4] == ["1", "0", "0"]
                print(t, name, len(op) + 1, "bytes")
        if mixed and t == 900 and op.startswith("#"):
            assert stm.status[1:4] == ["1", "90", "90"]
            t += 1
            extra = stm(t, SET)
            print(t, "SET", extra[0])
            assert "code=BAD_TYPE" in extra[0]
            assert stm.status[1:5] == ["0", "0", "0", "cancel"]
            replies.extend(extra)
        trace.status = stm.status
        if op != "?" and before != stm.status[:4]:
            print(t, "phase active left_pm right_pm", *stm.status[:4])
        return replies

    trace.status = stm.status
    plan = value(dirs="FF", goals=(90, 90), cap=(90, 90), seconds=2)
    state, pwm, writes, row = run((trace, esp), plan, stop=3200)
    print(row, state["reason"], state["proof47"])
    assert list(starts) == ["SEL", "ARM", "ZERO", "START", plan]
    assert pwm[0] == (starts["START"] + 400, 90, 90)
    assert writes.count(old.STOP) == 1
    log = dict(item.split("=", 1) for item in row.strip().split(",")[1:])
    assert log["reason"] == ("cancel" if mixed else "time")
    assert int(log["off"]) == (901 if mixed else pwm[0][0] + 2000)
    proof = state["proof47"]
    assert proof["stage"] == 3 and proof["ack"] < proof["first"]
    assert proof["second"] - proof["first"] == 100
