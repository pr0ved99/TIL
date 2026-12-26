"""C-67, isolated UART and browser tests against the code in the guide."""
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "air_drive_c48")]
from test_c48 import boards, bridge, build_bridge, c25, driver, exercise, gate, offline_page, old, process, select
from test_recovery import handshake, sample


def request(boards, age=80):
    stm, esp = boards
    ticket = old.snapshot(esp, 899)["k44"]
    assert ticket and old.snapshot(esp, 910)["wait44"]
    if age >= 100:
        sample(stm, esp, 400, 950, "H")
    accepted, *lines = esp(850 + age, select("R", ticket))
    assert accepted == "WS 1"
    return lines


@pytest.mark.parametrize("age", [109, 110, 138, 149])
def test_window(boards, age):
    stm, esp = boards
    lines = request(boards, age)
    if age == 109:
        assert len(lines) == 1 and lines[0].startswith("SEL,AS1,")
        echo, = stm(449, lines[0])
        assert echo.startswith("ECHO,AS1,") and ",SEL," in echo
    else:
        assert lines == ["\x18", old.STOP]
        view = old.snapshot(esp, 851 + age)
        assert view["phase"] == "LINK_STOP" and view["echoes"] == 0
        assert view["reason"] == "sel_window"
        d = view["start67"]
        assert d["admit"] == d["tx"] == age and not d["sent"]
        assert d["rx"] == d["check"] == -1 and not d["why"]
    assert stm.status[2:4] == ["0", "0"]


def at_stop(boards, stop_tick, reason):
    """Deliver the exact DISARM issued by the bridge, then two distinct TELs."""
    stm, esp = boards
    stage1 = old.snapshot(esp, stop_tick + 549)
    assert stage1["phase"] == "LINK_STOP" and stage1["reason"] == reason
    assert stage1["proof47"]["stage"] == 1 and stage1["echoes"] == 0
    assert "start67" not in old.snapshot(esp, stop_tick + 549, who=2)
    tick = (stop_tick // 100 + 1)*100
    for t, op in [(stop_tick, "$"), (tick, "#"), (tick + 100, "#")]:
        outgoing = [out for reply in stm(t, op) for out in esp(t + 550, reply)]
        assert all(out.startswith("E41,") for out in outgoing)
        assert stm.status[1:4] == ["0", "0", "0"]
    end = old.snapshot(esp, tick + 651)
    assert end["phase"] == "LINK_ABORTED" and end["reason"] == reason
    assert end["proof47"] == dict(stage=3, stm=11, stop=4167, ack=stop_tick,
                                   first=tick, second=tick+100)
    assert end["start67"] == stage1["start67"]
    return end


@pytest.mark.parametrize(("fault", "why", "age"), [
    ("", "expired", 150), ("", "expired", 155),
    ("x", "adc_channel", 149), ("v", "voltage", 149), ("g", "gyro_fault", 149),
])
def test_reason_reaches_owner(boards, fault, why, age):
    stm, esp = boards
    line, = request(boards, 105)
    if fault:
        assert not stm(300 + age - 1, fault)
    error, = stm(300 + age, line)
    assert error == f"N67,{line},{age:08X},{age:08X},{why}"
    assert esp(850 + age + 12, error) == ["\x18", old.STOP]
    # No admission on a duplicate after the first negative response.
    assert not esp(850 + age + 13, error)
    d = at_stop(boards, 480, "sel_reject")["start67"]
    assert d == dict(base=72, offer=2, admit=105, tx=105, sent=True,
                     rx=age, check=age, why=why, next=0, pair="")


@pytest.mark.parametrize("drop", ["selection", "rejection", "bad_s41"])
def test_no_correlated_nack(boards, drop):
    stm, esp = boards
    line, = request(boards, 105)
    if drop == "rejection":
        nack, = stm(450, line)
        assert nack.startswith("N67,")
    rows = stm(500, "#")
    if drop == "bad_s41":
        rows = ["S41,?" if l.startswith("S41,") else l for l in rows]
    outputs = [out for frame in rows for out in esp(1050, frame)]
    assert outputs == ["\x18", old.STOP]
    d = at_stop(boards, 530, "new_offer")["start67"]
    assert d["why"] == "" and d["sent"] and d["rx"] == d["check"] == -1
    assert (d["next"], d["pair"]) == {
        "selection": (2, "MISMATCH"), "rejection": (0, "CHECK"), "bad_s41": (0, "FORMAT")
    }[drop]


@pytest.mark.parametrize("change", ["boot", "direction", "offer", "stamp", "base", "cut",
                                    "session", "syntax", "range", "reason", "too_long", "approval"])
def test_wrong_nack_never_arms_or_claims_a_reason(boards, change):
    stm, esp = boards
    line, = request(boards, 105)
    error, = stm(450, line)
    parts = error.split(",")
    col = dict(boot=4, session=5, base=6, offer=7, direction=8, stamp=10,
               syntax=11, range=12, reason=13, too_long=13, approval=13)
    if change == "cut":
        error = error[:30]
    else:
        parts[col[change]] = {"direction": "MXULF090050143", "syntax": "0000000Z",
                              "range": "00000095", "reason": 'a"b',
                              "too_long": "x"*19, "approval": "accepted"}.get(change, "FFFFFFFF")
        error = ",".join(parts)
    assert esp(1012, error) == ["\x18", old.STOP]
    d = at_stop(boards, 480, "link_reply")["start67"]
    assert d["rx"] == -1 and not d["why"]


def test_simulated_delay_between_admission_and_dispatch(gate, driver, tmp_path, monkeypatch):
    host = (old.HERE / "esp.c").read_text()
    trace = 'printf("WS %u\\n", accepted);'
    assert host.count(trace) == 1
    (tmp_path / "esp.c").write_text(host.replace(trace, trace+" if (accepted) mock_now_ms += 5;"))
    with monkeypatch.context() as patch:
        patch.setattr(old, "HERE", tmp_path)
        (tmp_path / "gate.c").write_bytes((gate.parent / "gate.c").read_bytes())
        delayed = build_bridge(tmp_path / "gate", 99)
    with process(driver) as stm, process(delayed) as esp:
        handshake(stm, esp, 0)
        for t in (100, 200, 300):
            sample(stm, esp, t, t+550, "H")
        assert request((stm, esp), 105) == ["\x18", old.STOP]
        d = at_stop((stm, esp), 440, "sel_window")["start67"]
        assert d["admit"] == 105 and d["tx"] == 110 and not d["sent"]


@pytest.mark.parametrize("action", ["release", "hold", "reject"])
def test_browser_ticket_and_record(boards, bridge, tmp_path, action):
    stm, esp = boards
    with c25.Chrome(tmp_path) as c:
        c.page(offline_page(bridge))
        js = c.evaluate
        assert js("peer.onopen();sent.pop()") == "HELLO"
        view = old.snapshot(esp, 860)
        js(f"feed({json.dumps(view)});air.click();side.value='R';side.onchange();arm.click()")
        js("clock+=20")
        c.call("Input.dispatchKeyEvent", type="keyDown", code="KeyW", key="w")
        assert not js("sent.length")
        if action == "release":
            c.call("Input.dispatchKeyEvent", type="keyUp", code="KeyW", key="w")
        fresh = old.snapshot(esp, 909)
        assert fresh["k44"] and old.snapshot(esp, 910)["wait44"]
        js(f"clock+=29;feed({json.dumps(fresh)})")
        if action == "release":
            assert not js("sent.length") and not js("live")
            return
        cmd = js("sent.pop()")
        assert cmd == select("R", fresh["k44"])
        js("start();tick()")
        assert not js("sent.length")
        if action == "hold":
            return
        sample(stm, esp, 400, 950, "H")
        out = esp(955, cmd)
        assert len(out) == 2, out
        ok, req = out
        assert ok == "WS 1"
        js("clock+=46;feed({kind:'pv_ack',boot:99,session:1,q:1,accepted:true})")
        nack, = stm(450, req)
        assert esp(1012, nack) == ["\x18", old.STOP]
        stopping = old.snapshot(esp, 1013)
        js(f"clock+=58;feed({json.dumps(stopping)})")
        end = at_stop(boards, 480, "sel_reject")
        js(f"clock+=138;feed({json.dumps(end)})")
        assert js("result.textContent") == "중단 · 정지 확인 · sel_reject"
        # Intercept only the local browser download. Inspect the Blob made by its real button.
        js("""URL.createObjectURL=blob=>{window.saved=blob;return 'blob:offline'};
              HTMLAnchorElement.prototype.click=function(){window.name67=this.download};
              save.click()""")
        assert js("name67.startsWith('TMR_C48_') && name67.endsWith('.json')")
        saved = json.loads(js("saved.text()"))
        assert saved["events"][-2]["start67"] == end["start67"]
        assert saved["events"][-2]["proof47"] == end["proof47"]
        assert saved["result"] == js("result.textContent")
        assert not js("save.disabled") and not js("sent.length")


@pytest.mark.parametrize("side", ["L", "R"])
def test_nominal_diagnostic_is_separate_from_stop_proof(boards, side):
    result, on, commands, status = exercise(boards, side)
    assert result["phase"] == "LINK_OK" and result["proof47"]["stage"] == 3
    # Count acknowledged steps in this simulated run. DISARM has a separate ACK.
    assert result["echoes"] == len(commands) - 1 and len(on) == 500
    assert commands.count(old.STOP) == 1 and status[1:4] == ["0", "0", "0"]
    d = result["start67"]
    assert d["base"] == 72 and d["offer"] == 2 and d["sent"]
    assert d["admit"] == d["tx"] == 20 and d["rx"] == -1
    assert 0 < d["check"] < 150 and d["why"] == "accepted"
    assert not d["pair"] and not d["next"]
