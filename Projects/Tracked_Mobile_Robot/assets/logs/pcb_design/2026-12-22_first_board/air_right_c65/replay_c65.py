"""C-65 host experiment against C-64 code. All link delays are synthetic.

Use the RAM-only fixtures from the C-64 checkout. Never send ARM or KEEP.
"""
from pathlib import Path
import sys

import pytest

TESTS = Path(__file__).resolve().parents[5] / "03_Firmware/tests"
sys.path[:0] = [str(TESTS), str(TESTS / "air_drive_c48")]
from test_c48 import boards, bridge, build_bridge, driver, gate, old, process, select
from test_recovery import handshake, sample


def request(stm, esp):
    # C-48 host fixture: S41 stamp 300 on STM, received at 850 on ESP.
    # WS sends a ticket at age 80. That browser request is still in flight
    # when the next view reports wait44. The WS handler sees it at age 139.
    ticket = old.snapshot(esp, 930)["k44"]
    assert ticket
    sample(stm, esp, 400, 950, "H")
    assert old.snapshot(esp, 980)["wait44"]
    assert esp(988, "=") == ["MATCH 11 99"]
    return esp(989, select("R", ticket))


@pytest.mark.parametrize("age", [149, 150, 155, None], ids=["early", "boundary", "late", "omitted"])
def test_c65_selection(boards, age):
    stm, esp = boards
    accepted, frame = request(stm, esp)
    assert accepted == "WS 1" and frame.startswith("SEL,AS1,")
    assert len(frame) == 85 and frame.endswith(",0000012C")  # 300 ms
    reply = [] if age is None else stm(300 + age, frame)
    if age == 149:
        assert len(reply) == 1 and reply[0].startswith("ECHO,AS1,") and ",SEL," in reply[0]
        assert stm.status[:4] == ["1", "1", "0", "0"]
        return  # Do not forward the echo to the next phase.
    assert not reply and stm.status[1:4] == ["0", "0", "0"]

    recovery(stm, esp, "MISMATCH" if age is None else "CANCEL", "new_offer", 510)


def test_c65_expires_in_esp(gate, driver, tmp_path, monkeypatch):
    # Delay only the PC fixture clock between WS admission and UART dispatch.
    # No change to the production code or its 150 ms deadline.
    host = (old.HERE / "esp.c").read_text()
    trace = 'printf("WS %u\\n", accepted);'
    assert host.count(trace) == 1
    (tmp_path / "esp.c").write_text(host.replace(
        trace, trace + " if (accepted) mock_now_ms += 11;"))
    with monkeypatch.context() as patch:
        patch.setattr(old, "HERE", tmp_path)
        delayed = build_bridge(gate, 99)
    with process(driver) as stm, process(delayed) as esp:
        handshake(stm, esp, 0)
        for t in (100, 200, 300):
            sample(stm, esp, t, t + 550, "H")
        assert request(stm, esp) == ["WS 1", "\x18", old.STOP]
        recovery(stm, esp, "CANCEL", "link_not_ready", 460)


def recovery(stm, esp, first, reason, ack):
    # Let the second S41 renewal at 700 precede the second post-stop TEL
    # at 701. The actual devices have independent schedules and clocks.
    states = []
    events = [(500, "#"), (ack, "$"), (601, "#"), (700, "#"), (701, "."),
              (800, "#"), (801, "."), (900, "#"), (1000, "#"), (1010, "."), (1100, "#")]
    for t, op in sorted(events):
        outputs = [out for line in stm(t, op) for out in esp(t + 550, line)]
        assert stm.status[1:4] == ["0", "0", "0"]
        if t in (500, 700, 900, 1100):
            states.append(esp(t + 551, "=")[0].split()[0])
        if t == 500 and ack == 510:
            assert outputs == ["\x18", old.STOP]  # "$" delivers this exact stop at 510.
        elif t in (900, 1100):
            assert len(outputs) == 1 and outputs[0].startswith("E41,")
            for line in stm(t + 10, outputs[0]):
                assert not esp(t + 560, line)
        else:
            assert not outputs
    assert states == [first, "CANCEL", "CHECK", "MATCH"]
    result = old.snapshot(esp, 1661)
    assert (result["phase"], result["reason"], result["echoes"]) == ("LINK_ABORTED", reason, 0)
    assert result["proof47"] == dict(stage=3, stm=11, stop=4167, ack=ack, first=601, second=701)
