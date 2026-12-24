"""PC only. Two isolated processes connected through LF-delimited byte records."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in ("sensor_link_c41", "air_sensor_c40")]
import test_c41 as prior
from test_c41 import c25
from test_c38 import GROUND, gate
from air_policy import vector

STOP = "DISARM,seq=4167"


@pytest.fixture(scope="module")
def controller():
    with prior.adc_host(c25.CORE, HERE / "stm.c") as exe:
        yield exe


@pytest.fixture(scope="module")
def operator_exe(gate):
    root = gate.parent
    unit = (root / "gate.c").read_text().split("#define main read_c25")[0]
    esp = c25.pc.ESP.parent
    (root / "link44.c").write_text(unit + (HERE / "esp.c").read_text())
    subprocess.run([*c25.FLAGS, "-Wno-unused-function", "-I", esp, "-I", c25.HERE,
                    root / "link44.c", *sorted(esp.glob("wifi_control_*.c")), "-o", root / "link44"],
                   check=True, timeout=25)
    return root / "link44"


@contextmanager
def process(exe):
    with subprocess.Popen([exe], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
        def run(t, op="."):
            p.stdin.write(f"{t} {op}\n")
            p.stdin.flush()
            rows = []
            for row in p.stdout:
                if row.startswith("END "):
                    run.status = row.rstrip().split()[1:]
                    return rows
                rows.append(row.rstrip("\n"))
            raise AssertionError(f"exit at {t} {op}")
        try:
            yield run
        finally:
            p.stdin.close()
            assert p.wait(timeout=3) == 0


def snapshot(esp, t, who=1):
    row, = esp(t, f"?{who}")
    data = json.loads(row)
    assert data["ticket"] == 0
    return data


def select(side="L", ticket=1, who=1):
    return f"BV,LINK,b=99,s={who},q=1,k={ticket},p={vector(side)}"


def boot(stm, esp):
    assert esp(500) == ["\x18"]
    assert esp(600) == ["\x18", "DISARM,seq=70"]
    # The ADC boot tag appears after startup. No synthetic reordering of replies.
    ack, = stm(50, "DISARM,seq=70")
    assert esp(610, ack) == ["PING,seq=71"]
    pong, = stm(70, "PING,seq=71")
    assert not esp(630, pong)
    for row in stm(100, "#"):
        for out in esp(660, row):
            assert out == prior.msg(100, 11, 99, 1, "E")
            stm(110, out)
    for row in stm(200, "#") + stm(300, "#"):
        for out in esp(800, row):
            assert out == prior.msg(300, 11, 99, 2, "E")
            stm(310, out)
    esp.last_view = data = snapshot(esp, 811)
    assert data["phase"] == "WAIT" and data["k44"] == 1 and data["drive"] is False


@pytest.fixture
def peers(controller, operator_exe):
    with process(controller) as stm, process(operator_exe) as esp:
        boot(stm, esp)
        yield stm, esp


def test_select(peers):
    stm, esp = peers
    ok, request = esp(812, select())
    assert ok == "WS 1" and request.startswith("SEL,DS1,")
    reply, = stm(321, request)
    assert reply.startswith("ECHO,DS1,")
    arm, = esp(830, reply)
    assert arm.startswith("ARM,DS1,") and esp.status == ["2", "1", "-"]


def chain(stm, esp, side, fault="", browser=None):
    """Two 10 ms UART legs, 100 ms TEL/K1, a 50 ms browser cycle."""
    commands, receipts, feedback = [], [], []
    pending = None
    q = 1
    stopped = False
    for t in range(320, 6520, 10):
        now = t + 500
        outputs = []
        if t == 320:
            initial = select(side)
            if browser:
                # Use the actual token issued in boot().
                browser("feed(" + json.dumps(esp.last_view) + ")")
                initial = browser(f"document.querySelector('#test44{side}').click();sent.pop()")
                assert initial == select(side)
            outputs.extend(esp(now, initial))
            if browser:
                browser("feed({kind:'pv_ack',boot:99,session:1,q:1,accepted:true})")
        if t % 50 == 0:
            snap = snapshot(esp, now)
            if snap["phase"] in ("LINK_OK", "LINK_ABORTED", "LINK_UNCONFIRMED"):
                if browser:
                    browser(f"clock={t};feed({json.dumps(snap)})")
                return commands, receipts, snap
            if browser and snap["phase"] == "LINK_STOP":
                assert browser(f"clock={t};feed({json.dumps(snap)});sent.length") == 0
            if snap["phase"] == "LINK" and snap.get("k44"):
                if browser:
                    action = browser(f"clock={t};feed({json.dumps(snap)});sent.pop()||null")
                    if action:
                        assert action.startswith("BV,HOLD,")
                        q += 1
                        assert action == f"BV,HOLD,b=99,s=1,q={q},k={snap['k44']},sel=1"
                        outputs.extend(esp(now, action))
                        browser("feed({kind:'pv_ack',boot:99,session:1,q:"+str(q)+",accepted:true})")
                elif t % 100 == 0 and fault != "no_hold":
                    q += 1
                    outputs.extend(esp(now, f"BV,HOLD,b=99,s=1,q={q},k={snap['k44']},sel=1"))
        for line in feedback:
            if line.startswith("ECHO,"):
                receipts.append(line)
                if fault == "no_echo" and len(receipts) == 5:
                    continue
                if fault == "old" and len(receipts) == 5:
                    line = receipts[-2]
                if fault == "race" and len(receipts) == 5:
                    line = "#" + line
            if line.startswith("ACK,") and fault == "no_stop_ack":
                continue
            if line.startswith("TEL,") and stopped and fault == "no_stop_tel":
                continue
            if fault == "serial" and t > 440 and line.startswith("TEL,"):
                line = line.replace("err=0", "err=1")
            if fault == "high" and t > 440 and line.startswith("K1,"):
                line = line.replace("BOTH_LOW","J7_ONLY").replace("j7_uv=0","j7_uv=12500000")
            outputs.extend(esp(now, line))
        if fault == "release" and t == 440:
            outputs.extend(esp(now, "BV,RELEASE,b=99,s=1,q=3,sel=1"))
        if fault in ("power", "high") and t == 440:
            outputs.extend(esp(now, c25.k1(5, 440)))
        if fault in ("serial", "glitch") and t == 440:
            outputs.extend(esp(now, c25.tel(440).replace("err=0", "err=1")))
        outputs.extend(esp(now))

        feedback = stm(t, "#" if t % 100 == 0 else ".")
        if pending:
            if pending == STOP:
                stopped = True
                if fault != "no_stop":
                    feedback += stm(t, "$")
            elif not pending.startswith("E41,"):
                feedback += stm(t, pending)
        assert "WS 0" not in outputs
        if STOP in outputs:
            assert outputs[-2:] == ["\x18", STOP]
            assert not stopped
        writes = [x for x in outputs if x != "\x18" and not x.startswith("WS ")]
        assert len(writes) <= 1
        pending = writes[0] if writes else None
        if pending and not pending.startswith("E41,"):
            commands.append(pending)
    raise AssertionError((commands[-3:], receipts[-3:], snap, stm.status, esp.status))


@pytest.mark.parametrize("side", ["L", "R"])
def test_full(peers, side):
    cmds, echoes, result = chain(*peers, side)
    assert len(cmds) == 46 and len(echoes) == 45
    assert cmds[-1] == STOP and result["phase"] == "LINK_OK"
    assert result["echoes"] == 45 and result["drive"] is False
    stamp = 300
    for i, (cmd, reply) in enumerate(zip(cmds, echoes)):
        op = ["SEL", "ARM", "ZERO", "START", "KEEP"][min(i, 4)]
        fixed = "DS1,00000063,0000000B,00000001,00000048,00000002," + vector(side)
        assert cmd == f"{op},{fixed},{72+i:08X},{stamp:08X}"
        tick = int(reply[-8:], 16)
        assert reply == f"ECHO,{fixed},{op},{72+i:08X},{tick:08X}"
        assert stamp < tick < stamp + 300
        stamp = tick


@pytest.mark.parametrize("fault", ["no_echo", "old", "race", "no_hold", "release", "serial", "high", "glitch",
                                   "power", "no_stop_ack", "no_stop_tel", "no_stop"])
def test_interrupt(peers, fault):
    cmds, echoes, result = chain(*peers, "L", fault)
    assert cmds[-1] == STOP and cmds.count(STOP) == 1
    assert result["phase"] == ("LINK_UNCONFIRMED" if fault.startswith("no_stop") or
                                fault in ("high", "serial") else "LINK_ABORTED")
    if fault in ("old", "race", "no_echo"):
        assert len(echoes) == 5 and result["echoes"] == 4


@contextmanager
def page(operator_exe, tmp_path):
    source = c25.invoke(operator_exe, "", "page")
    stub = """<script>
    window.clock=320;
    Object.defineProperty(performance,'now',{value:()=>clock});
    window.sent=[];
    window.WebSocket=class{
      static OPEN=1;
      constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(s){sent.push(s)} close(){this.readyState=3}
    };
    window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    window.label=()=>document.getElementById('result44').textContent;
    </script>"""
    with c25.Chrome(tmp_path) as chrome:
        chrome.page(source.replace("<script>", stub+"<script>", 1))
        chrome.resize(360, 820)
        js = chrome.evaluate
        assert js("peer.onopen();sent.pop()") == "HELLO"
        assert js("document.getElementById('test44L').disabled && document.getElementById('arm').disabled")
        yield js


def test_real_page_to_stm(peers, operator_exe, tmp_path):
    with page(operator_exe, tmp_path) as js:
        cmds, echoes, result = chain(*peers, "R", browser=js)
        assert cmds[-1] == STOP and len(echoes) == 45 and result["phase"] == "LINK_OK"
        assert "45 / 45 · 정지 확인" in js("label()")
        assert js("document.getElementById('arm').disabled && !sent.length"), js("sent")
        assert js("document.getElementById('test44').scrollWidth<=document.getElementById('test44').clientWidth")


def test_page_abort_and_no_autostart(peers, operator_exe, tmp_path):
    _, esp = peers
    with page(operator_exe, tmp_path) as js:
        assert js(f"feed({json.dumps(esp.last_view)});sent.length") == 0
        assert js("document.getElementById('test44L').click();sent.pop()") == select()
        assert js("dispatchEvent(new KeyboardEvent('keydown',{code:'Space'}));sent.pop()") == \
               "BV,RELEASE,b=99,s=1,q=2,sel=1"
        assert js("dispatchEvent(new Event('blur'));sent.length") == 0
        assert "미확인" in js("peer.onclose();label()")


@pytest.mark.parametrize("wrong", [
    select().replace("LINK", "AIR"), GROUND,
    select().replace(vector("L"), "MXULF090050100"), select().replace("b=99", "b=98"),
    select(ticket=2), select(who=2), select() + ",x=1", select().replace("s=1", "s=0"),
    select().replace("k=1", "k=01")
])
def test_wrong_selection(peers, wrong):
    _, esp = peers
    assert esp(812, wrong) == ["WS 0"]
    assert snapshot(esp, 815)["phase"] == "WAIT"


@pytest.mark.parametrize("change", ["s0", "high", "motion", "old_tel", "no_encoder", "old_k1",
                                     "bypass", "ticket", "restart"])
def test_preconditions(peers, change):
    _, esp = peers
    row = c25.tel(315)
    altered = {"s0": row.replace("ESTOP_ACTIVE", "ESTOP_LATCHED"), "high": c25.k1(4, 315),
               "motion": row.replace("left_cps=0", "left_cps=10"),
               "no_encoder": row.replace("encoder_valid=1", "encoder_valid=0"),
               "old_k1": c25.k1(3, 300, 0, 0, "BOTH_LOW"), "restart": prior.msg(315, 12),
               "bypass": row.replace("FAULT", "DISARMED").replace("ESTOP_ACTIVE", "DISARM")}
    if change in altered:
        esp(815, altered[change])
    at = {"ticket": 961, "old_tel": 1050}.get(change, 816)
    assert esp(at, select()) == ["WS 0"]
    assert snapshot(esp, at)["owner"] == 0


@pytest.mark.parametrize("field", range(10))
def test_stm_full_request_match(peers, field):
    stm, esp = peers
    _, msg = esp(815, select())
    parts = msg.split(",")
    parts[field] = {"SEL": "ARM", "DS1": "AS1"}.get(parts[field], parts[field][:-1] + "F")
    if field == 4:
        # STM learns the session from SEL. ESP owns the original and detects
        # substitution on echo. STM then checks it on each subsequent frame.
        reply, = stm(325, ",".join(parts))
        assert esp(835, reply) == ["\x18", STOP]
        assert not prior.select(stm(345, "$"), "ECHO,")
        return
    assert not prior.select(stm(325, ",".join(parts)), "ECHO,")
    assert stm.status[0] == "0"
    if field != 1:
        assert not prior.select(stm(330, msg), "ECHO,")


@pytest.mark.parametrize("event", ["!", "^", "+", "%", "$", "replay", "unknown", "both", "expiry"])
def test_stm_revocation_and_stop_precedence(peers, event):
    stm, esp = peers
    _, msg = esp(815, select())
    if event == "both":
        rows = stm(325, "&" + msg)
    else:
        echo, = stm(325, msg)
        next_msg, = esp(835, echo)
        assert stm.status[0] == "1"
        if event == "expiry":
            for ms in (400, 500, 600, 624):
                stm(ms, "#" if ms % 100 == 0 else ".")
            assert stm.status[0] == "1"
            rows = stm(625, next_msg)
        else:
            rows = stm(345, {"replay": msg, "unknown": "ARM,seq=73"}.get(event, event))
    assert not prior.select(rows, "ECHO,") and stm.status[0] == "0"
    if event in ("both", "$"):
        assert prior.select(rows, "ACK,seq=4167,type=DISARM,")
    assert not prior.select(stm(650, msg), "ECHO,")


@pytest.mark.parametrize("op", ["!", "$", "#", "timeout", "late", "hold", "stale", "missing",
                                "tamper", "wrong_tag", "wrong_clock", "short"])
def test_esp_stop_first(peers, op):
    stm, esp = peers
    _, msg = esp(815, select())
    echo, = stm(325, msg)
    if op == "timeout":
        assert esp(964) == []
        rows = esp(965)
    elif op == "late":
        rows = esp(965, echo)
    elif op == "hold":
        rows = esp(1015, echo)
    elif op == "stale":
        rows = esp(835, echo[:-8] + "0000012C")
    elif op == "missing":
        rows = esp(835, echo[:-1])
    elif op == "tamper":
        rows = esp(835, echo.replace("SEL", "ARM"))
    elif op == "wrong_tag":
        rows = esp(835, echo.replace(vector("L"), vector("R")))
    elif op == "wrong_clock":
        rows = esp(835, echo[:-8] + "00000230")
    elif op == "short":
        rows = esp(836, "%" + echo)
        assert snapshot(esp, 840)["phase"] == "LINK_UNCONFIRMED"
    else:
        rows = esp(835, op + echo if op == "#" else op)
    assert rows == ["\x18", STOP]
    assert not esp(1020, echo)
    assert snapshot(esp, 1025)["echoes"] == (1 if op == "short" else 0)


def test_alloc_exhaustion(peers):
    _, esp = peers
    esp(812, "+")
    assert esp(815, select()) == ["WS 1"]
    assert snapshot(esp, 820)["phase"] == "LINK_UNCONFIRMED"


def test_late_hold_rejection_waits_for_stop(peers, operator_exe, tmp_path):
    _, esp = peers
    with page(operator_exe, tmp_path) as js:
        js(f"feed({json.dumps(esp.last_view)});document.getElementById('test44L').click()")
        js("feed({kind:'pv_ack',boot:99,session:1,q:1,accepted:true})")
        view = dict(esp.last_view, owner=1, sel=1, k44=9, phase="LINK", echoes=44)
        assert js(f"clock=410;feed({json.dumps(view)});sent.pop()").startswith("BV,HOLD,")
        assert "확인 중" in js("feed({kind:'pv_ack',boot:99,session:1,q:2,accepted:false});label()")
        # C-47 requires the same DISARM evidence the real ESP sends on LINK_OK.
        view.update(k44=0, phase="LINK_OK", echoes=45,
                    proof47=dict(stage=3, stm=11, stop=4167, ack=5010, first=5100, second=5200))
        assert "45 / 45 · 정지 확인" in js(f"clock=510;feed({json.dumps(view)});label()")


def idle_period(stm, esp, t, op="#"):
    """Advance the real paired controllers through an idle 100 ms TEL interval."""
    for row in stm(t, op):
        for out in esp(t + 500, row):
            assert out.startswith("E41,")
            assert not stm(t + 10, out)


def test_idle_buttons_stable_during_s41_renewal(peers, operator_exe, tmp_path):
    stm, esp = peers
    with page(operator_exe, tmp_path) as js:
        for t in range(311, 1112, 50):
            if t > 311 and t % 100 == 11:
                idle_period(stm, esp, t - 11)
            view = snapshot(esp, t + 500)
            assert view["drive"] is False
            assert (view["k44"] == 0) == (view.get("wait44") is True) == ((t-300) % 200 >= 100)
            assert js(f"clock={t};feed({json.dumps(view)});"
                      "!test44L.disabled && !test44R.disabled && arm.disabled && !sent.length")
            assert js("label()") == "통신 확인 가능 · 한쪽을 선택해 줘"


@pytest.mark.parametrize("side,offset", [("L", 100), ("R", 149), ("L", 150), ("R", 199)])
def test_click_between_offers_uses_only_next_ticket(peers, operator_exe, tmp_path, side, offset):
    stm, esp = peers
    idle_period(stm, esp, 400)
    wait = snapshot(esp, 800 + offset)
    assert wait["k44"] == 0 and wait["wait44"] and not wait["drive"]
    with page(operator_exe, tmp_path) as js:
        js(f"feed({json.dumps(esp.last_view)});clock={300+offset};feed({json.dumps(wait)})")
        assert js(f"test44{side}.click();test44L.click();test44R.click();"
                  "test44L.disabled && test44R.disabled && !stop44.disabled && !sent.length")
        assert "대기" in js("label()")
        idle_period(stm, esp, 500)
        view = snapshot(esp, 1011)
        assert view["k44"] > esp.last_view["k44"]
        msg, = js(f"clock=511;feed({json.dumps(view)});sent.splice(0)")
        assert msg == select(side, view["k44"])
        accepted, request = esp(1012, msg)
        assert accepted == "WS 1" and request.startswith("SEL,DS1,")
        reply, = stm(521, request)
        assert reply.startswith("ECHO,DS1,")
        assert js(f"feed({json.dumps(view)});sent.length") == 0


@pytest.mark.parametrize("cause", ["stop", "space", "blur", "hidden", "close", "timeout",
                                    "session", "boot", "stale", "drive", "both", "missing", "high"])
def test_pending_click_cannot_resume(peers, operator_exe, tmp_path, cause):
    stm, esp = peers
    idle_period(stm, esp, 400)
    wait = snapshot(esp, 911)
    assert wait.get("wait44") and wait["k44"] == 0
    with page(operator_exe, tmp_path) as js:
        js(f"clock=411;feed({json.dumps(wait)});test44R.click()")
        assert js("sent.length") == 0
        events = {
            "stop": "stop44.click()",
            "space": "dispatchEvent(new KeyboardEvent('keydown',{code:'Space'}))",
            "blur": "dispatchEvent(new Event('blur'))",
            "hidden": "Object.defineProperty(document,'hidden',{value:true,configurable:true});"
                      "document.dispatchEvent(new Event('visibilitychange'));delete document.hidden",
            "close": "peer.onclose()",
        }
        if cause in events:
            js(events[cause])
        idle_period(stm, esp, 500, "^" if cause == "high" else "#")
        view = snapshot(esp, 1011)
        if cause == "high":
            assert not view.get("k44") and not view.get("wait44")
        changes = {"session": {"session": 2}, "boot": {"boot": 4}, "stale": {"fresh": False},
                   "drive": {"drive": True}, "both": {"wait44": True}, "missing": {"k44": 0}}
        now = 561 if cause == "timeout" else 511
        js(f"clock={now};feed({json.dumps(dict(view, **changes.get(cause, {})))})")
        # A late valid sample must never transmit a previously cancelled click.
        later = dict(esp.last_view, k44=1234)
        assert js(f"clock={now+50};feed({json.dumps(later)});sent.length") == 0


@pytest.mark.parametrize("age", [150, 199])
def test_admission_deadline_unchanged_during_renewal(peers, age):
    stm, esp = peers
    previous = snapshot(esp, 899)
    assert previous["k44"] > 0
    idle_period(stm, esp, 400)
    wait = snapshot(esp, 800 + age)
    assert wait["wait44"] and wait["k44"] == 0
    assert esp(800 + age, select(ticket=previous["k44"])) == ["WS 0"]
    assert snapshot(esp, 800 + age)["owner"] == 0


def test_missing_offer_expires_even_with_live_tel_and_k1(peers):
    stm, esp = peers
    idle_period(stm, esp, 400)
    for row in stm(500, "#"):
        if not row.startswith("S41,"):
            esp(1000, row)
    assert snapshot(esp, 1099).get("wait44")
    expired = snapshot(esp, 1100)
    assert not expired.get("k44") and not expired.get("wait44")
