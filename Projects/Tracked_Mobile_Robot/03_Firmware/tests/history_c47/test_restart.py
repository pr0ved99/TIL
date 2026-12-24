"""Host-only comparisons for a new ESP boot while the USB-powered STM keeps running."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"air_link_c44"))
from test_c44 import STOP, controller, gate, operator_exe, peers, prior, select, snapshot, vector


@pytest.mark.parametrize("used_before,new_boot,session,base,offer,accepted", [
    (False, 100, 2, 5000, 4, True),   # no previous selection on this STM
    (True,   99, 2, 5000, 4, True),   # same ESP, fresh session and sequence
    (True,  100, 2, 5000, 4, False),  # only the ESP boot tag changes
    (True,   99, 1, 5000, 4, False),  # old session
    (True,   99, 2,  100, 4, False),  # below previous reservation, above startup DISARM
    (True,   99, 2, 5000, 2, False),  # old offer
])
def test_stm_keeps_previous_link(peers, used_before, new_boot, session, base, offer, accepted):
    stm, esp = peers
    if used_before:
        _, request = esp(815, select())
        assert prior.select(stm(325, request), "ECHO,DS1,")
    assert prior.select(stm(350, "$"), "ACK,seq=4167")
    # A startup DISARM updates s_last_seq. It does not initialize the STM.
    assert prior.select(stm(360, "DISARM,seq=80"), "ACK,seq=80")
    stm(400, "#")
    for tick, number in ((500, 1), (700, offer)):
        assert prior.select(stm(tick, "#"), "S41,")
        stm(tick+10, prior.msg(tick, 11, new_boot, number, "E"))
        if tick == 500:
            stm(600, "#")
    request = (f"SEL,DS1,{new_boot:08X},0000000B,{session:08X},{base:08X},{offer:08X},"
               f"{vector('L')},{base:08X},{700:08X}")
    assert bool(prior.select(stm(725, request), "ECHO,DS1,")) == accepted
    assert stm.status[0] == str(int(accepted))
    stm(800, "#")
    assert bool(prior.select(stm(900, "#"), "S41,")) == (not accepted)


def test_new_offer_before_first_echo_stops_once(peers):
    stm, esp = peers
    # The button was pressed late in an offer. A new S41 arrives before 150 ms.
    for line in stm(400, "#"):
        esp(900, line)
    ack, request = esp(920, select())
    assert ack == "WS 1" and request.startswith("SEL,DS1,")
    # Drop delivery of SEL. The same symptom also occurs without stale IDs.
    writes = []
    for line in stm(500, "#"):
        writes.extend(esp(1000, line))
    assert writes == ["\x18", STOP]
    for t, op in ((510, "$"), (600, "#"), (700, "#")):
        for line in stm(t, op):
            assert STOP not in esp(t+500, line)
    view = snapshot(esp, 1210)
    assert view["phase"] == "LINK_ABORTED" and view["reason"] == "new_offer"
    assert view["echoes"] == 0 and view["proof47"]["stage"] == 3
