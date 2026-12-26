"""Compare the two browser records with isolated PC executions of the C-64 code."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "air_right_c65"))
from replay_c65 import boards, bridge, driver, gate, old, sample, select


def record(folder, filename):
    path = HERE.parent / folder
    data = (path / filename).read_bytes()
    assert f"{sha256(data).hexdigest()}  {filename}" in (path / "SHA256SUMS").read_text().splitlines()
    return json.loads(data)


def states(trial):
    return [v for v in trial["events"] if v["event"] == "state"]


def incident():
    return record(HERE.name, "TMR_C48_1798303975756.json")


def signature(view):
    return (view["phase"], view["echoes"], view["reason"], view.get("proof47", {}).get("stage", 0),
            view["left"], view["right"], view["lc"], view["rc"])


def test_real_browser_records():
    failed = incident()
    passed = record("air_right_c65_retry", "TMR_C48_1798303367542.json")
    assert failed["boot"] != passed["boot"]
    assert states(failed)[-1]["proof47"]["stm"] != states(passed)[-1]["proof47"]["stm"]
    for trial in (failed, passed):
        assert trial["schema"] == 48 and trial["side"] == "R"
        assert trial["events"][0] == dict(event="request", ms=0, op="AS1_W", q=1)
    events = failed["events"]
    assert [e["event"] for e in events] == ["request", "ack"] + 5*["state"] + ["end"]
    assert events[1] == dict(event="ack", q=1, ms=56, accepted=True)
    assert events[-1] == dict(event="end", ms=296, text=failed["result"])
    assert failed["result"] == "중단 · 정지 확인 · new_offer"
    for view, ms, stage, phase in zip(states(failed), (56, 126, 186, 246, 296), (0, 1, 2, 2, 3),
                                      ["LINK"] + ["LINK_STOP"]*3 + ["LINK_ABORTED"]):
        assert view["ms"] == ms and view["fresh"] and view["drive"] and view["target"] == 2
        assert view["boot"] == failed["boot"] and view["owner"] == view["session"] == failed["session"]
        assert signature(view) == (phase, 0, "new_offer" if stage else "", stage, 0, 0, 0, 0)
    proof = states(failed)[-1]["proof47"]
    assert proof == dict(stage=3, stm=3364632831, stop=1926052468, ack=21702, first=21742, second=21842)
    # Same reason on a different firmware and at a different stage.
    coast = states(record("air_right_c63", "TMR_C48_1798296157409.json"))
    assert any(s["right"] == 90 for s in coast)
    assert signature(coast[-1])[:4] == ("LINK_UNCONFIRMED", 47, "new_offer", 2)
    positive = states(passed)
    assert [(s["ms"], s["echoes"]) for s in positive[:3]] == [(61, 0), (91, 2), (152, 4)]
    assert next(s["ms"] for s in positive if s["right"] == 90) == 632
    assert (positive[-1]["phase"], positive[-1]["echoes"]) == ("LINK_OK", 53)


def issue(boards):
    # Fixture clocks: S41 generation at STM 300, reception at ESP 850.
    # Dispatch at ESP age 138 on an in-flight ticket issued at age 80.
    stm, esp = boards
    ticket = old.snapshot(esp, 930)["k44"]
    sample(stm, esp, 400, 950, "H")
    assert ticket and old.snapshot(esp, 980)["wait44"]
    status, request = esp(988, select("R", ticket))
    assert status == "WS 1" and request.startswith("SEL,AS1,")
    assert len(request) == 85 and request.endswith(",0000012C")
    return request


@pytest.mark.parametrize("cause", ["boundary", "missing_request", "input_guard"])
def test_same_visible_sequence(boards, cause):
    stm, esp = boards
    request = issue(boards)
    if cause == "boundary":
        assert not stm(450, request)   # STM age 150 = 138 + 12
    elif cause == "input_guard":
        assert not stm(448, "x")       # fixture reports invalid sensor channels
        assert not stm(449, request)   # STM age 149, still inside deadline
    # missing_request deliberately omits the frame on the ESP -> STM path.
    assert stm.status[1:4] == ["0", "0", "0"]
    observed = [old.snapshot(esp, 1000)]
    # Synthetic DISARM and telemetry offsets, NOT an estimate of device latency.
    for t, op, read_at in [(500, "#", 1051), (560, "$", 1111), (600, "#", 1171), (700, "#", 1251)]:
        lines = stm(t, op)
        assert stm.status[1:4] == ["0", "0", "0"]
        outgoing = [out for line in lines for out in esp(t+550, line)]
        if t == 500:
            offer, = [line for line in lines if line.startswith("S41,")]
            # The public JSON omits the first S41 peer and its disposition.
            peer, sequence = (int(v, 16) for v in offer.split(",")[-2:])
            pair_state, = esp(1050, "=")
            if cause == "boundary":
                assert (peer, sequence, pair_state) == (0, 0, "CANCEL 11 99")
            else:
                assert (peer, sequence, pair_state) == (99, 2, "MISMATCH 11 99")
            assert outgoing == ["\x18", old.STOP]
        else:
            assert all(t == 700 and out.startswith("E41,") for out in outgoing)
        observed.append(old.snapshot(esp, read_at))
    assert list(map(signature, observed)) == list(map(signature, states(incident())))
    p = observed[-1]["proof47"]
    assert (p["ack"], p["first"], p["second"]) == (560, 600, 700)


def test_accepted_selection_reply_alone_lost(boards):
    stm, esp = boards
    request = issue(boards)
    reply, = stm(449, request)         # STM age 149 = 138 + 11
    assert reply.startswith("ECHO,AS1,") and ",SEL," in reply
    assert stm.status[:4] == ["1", "1", "0", "0"]
    # Withhold just ECHO. Continue normal polls so the peer stays active.
    for t in range(450, 591, 10):
        lines = stm(t, "#" if t == 500 else ".")
        assert stm.status[:4] == ["1", "1", "0", "0"]
        assert not any(line.startswith("S41") for line in lines)
        outgoing = [out for line in lines for out in esp(t+550, line)]
        outgoing.extend(esp(t+550, "."))
        assert outgoing == (["\x18", old.STOP] if t == 590 else [])
    assert signature(old.snapshot(esp, 1141))[:4] == ("LINK_STOP", 0, "ack_timeout", 1)
