"""PC-only C-47 checks. Use the C-44 UART pair and the ESP's actual PAGE in Chrome."""
import json
from pathlib import Path
import sys
import time

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "air_link_c44"))
from test_c44 import (STOP, c25, chain, controller, gate, operator_exe,
                      page, peers, select, snapshot)


def export(js):
    assert js("!save47.disabled")
    rows = js("""
        URL.createObjectURL=blob=>{window.data47=blob;return 'blob:local'};
        HTMLAnchorElement.prototype.click=function(){window.name47=this.download};
        save47.click();data47.text().then(JSON.parse)
    """)
    assert js("name47.startsWith('TMR_C47_') && name47.endsWith('.json')")
    assert not any(key in json.dumps(rows) for key in ('ticket', 'k44', 'BV,'))
    assert js("test44.scrollWidth<=test44.clientWidth")
    assert js("arm.disabled")
    return rows


def feed(js, x, suffix=""):
    return js("feed("+json.dumps(x)+");"+suffix)


def begin(js, esp, wait=False):
    x = dict(esp.last_view)
    if wait:
        x.update(k44=0, wait44=True)
    msgs = feed(js, x, "test44L.click();sent.splice(0)")
    assert msgs == ([] if wait else [select()])
    assert js("save47.disabled")


def ack(js, q=1, accepted=True):
    feed(js, dict(kind="pv_ack", boot=99, session=1, q=q, accepted=accepted))


@pytest.mark.parametrize("fault,stage", [
    ("", 3), ("release", 3), ("no_hold", 3), ("no_echo", 3),
    ("no_stop", 1), ("no_stop_ack", 1), ("no_stop_tel", 2),
])
def test_uart_evidence(peers, fault, stage):
    stm, esp = peers
    assert "proof47" not in esp.last_view
    sent, _, view = chain(stm, esp, "L", fault)
    assert sent.count(STOP) == 1
    proof = view["proof47"]
    assert proof["stm"] == 11 and proof["stop"] == 4167 and proof["stage"] == stage
    assert view["phase"] == ("LINK_OK" if not fault else
                             "LINK_ABORTED" if stage == 3 else "LINK_UNCONFIRMED")
    assert (proof["ack"] > 0) == (stage >= 2)
    assert (proof["second"] - proof["first"]) == (100 if stage == 3 else 0)
    assert stage < 3 or proof["ack"] <= proof["first"] < proof["ack"] + 400
    assert "proof47" not in snapshot(esp, 7100, 2)
    assert snapshot(esp, 7100)["proof47"] == proof
    assert len(json.dumps(view).encode()) < 640


def test_no_sequence_no_disarm_claim(peers):
    _, esp = peers
    esp(812, "+")
    assert esp(815, select()) == ["WS 1"]
    view = snapshot(esp, 820)
    assert view["phase"] == "LINK_UNCONFIRMED"
    assert view["proof47"]["stage"] == view["proof47"]["stop"] == 0


def test_full_offline_export(peers, operator_exe, tmp_path):
    with page(operator_exe, tmp_path) as js:
        _, _, view = chain(*peers, "R", browser=js)
        assert "이 탭에만" in js("store47.textContent")  # data: URL has opaque origin
        assert "45 / 45 · 정지 확인" in js("label()")
        js("peer.onclose()")
        row, = export(js)
        assert row["side"] == "R" and row["sent"] and row["accepted"] is True
        assert row["proof"] == view["proof47"] and row["end"] == "complete"
        assert row["phase"] == "LINK_OK" and row["echoes"] == 45
        assert row["trigger"] is None and row["boot"] == 99 and row["session"] == 1
        assert row["events"][0]["event"] == "click" and row["events"][-1]["event"] == "end"
        assert [e["ms"] for e in row["events"]] == sorted(e["ms"] for e in row["events"])
        assert not js("sent.length")


@pytest.mark.parametrize("cause,action", [
    ("button", "stop44.click()"), ("space", "dispatchEvent(new KeyboardEvent('keydown',{code:'Space'}))"),
    ("blur", "dispatchEvent(new Event('blur'))"),
    ("hidden", "Object.defineProperty(document,'hidden',{value:true});"
               "document.dispatchEvent(new Event('visibilitychange'))"),
])
def test_release_cause_distinct_from_board_reason(peers, operator_exe, tmp_path, cause, action):
    _, esp = peers
    _, _, view = chain(*peers, "L", "release")
    with page(operator_exe, tmp_path) as js:
        begin(js, esp)
        ack(js)
        # Model the same q=2 HOLD and q=3 RELEASE as the paired C replay.
        live = dict(esp.last_view, phase="LINK", owner=1, sel=1, echoes=4, k44=2)
        js("clock=400")
        assert feed(js, live, "sent.pop()") == "BV,HOLD,b=99,s=1,q=2,k=2,sel=1"
        ack(js, 2)
        assert js(action+";stop44.click();sent.splice(0)") == ["BV,RELEASE,b=99,s=1,q=3,sel=1"]
        ack(js, 3)
        feed(js, view)
        assert "중단 · 정지 확인" in js("label()")
        row, = export(js)
        assert row["trigger"] == cause and row["reason"] == "released"
        assert row["end"] == "aborted" and row["proof"] == view["proof47"]
        assert [e["q"] for e in row["events"] if e["event"] == "pv_ack"] == [1, 2, 3]


@pytest.mark.parametrize("why", ["offer_timeout", "button", "identity", "not_ready", "pagehide"])
def test_cancel_before_write(peers, operator_exe, tmp_path, why):
    _, esp = peers
    with page(operator_exe, tmp_path) as js:
        begin(js, esp, True)
        if why == "button":
            js("stop44.click()")
        elif why == "pagehide":
            js("dispatchEvent(new Event('pagehide'))")
        else:
            if why == "offer_timeout":
                js("clock=470")
            feed(js, dict(esp.last_view, session=2 if why == "identity" else 1,
                          fresh=why != "not_ready"))
        feed(js, esp.last_view)
        assert js("!sent.length && test44L.disabled")
        row, = export(js)
        assert row["end"] == why and row["sent"] is False and row["accepted"] is None
        assert row["proof"] is None and row["echoes"] is None


@pytest.mark.parametrize("why", ["reject", "close", "bad_json", "identity", "buffer", "send_error"])
def test_interrupted_no_proof(peers, operator_exe, tmp_path, why):
    _, esp = peers
    with page(operator_exe, tmp_path) as js:
        if why in ("buffer", "send_error"):
            js("peer.bufferedAmount=2" if why == "buffer" else "peer.send=()=>{throw Error()}")
            feed(js, esp.last_view, "test44L.click()")
        else:
            begin(js, esp)
            if why == "reject":
                ack(js, 1, False)
            elif why == "bad_json":
                js("peer.onmessage({data:'oops'})")
            elif why == "identity":
                feed(js, dict(esp.last_view, boot=42))
            else:
                js("peer.onclose()")
        js("peer.onclose()")
        row, = export(js)
        assert row["end"] == why and row["proof"] is None
        assert row["sent"] == (why not in ("buffer", "send_error"))
        assert row["accepted"] is (False if why == "reject" else None)
        assert not js("sent.length")


@pytest.mark.parametrize("case", ["missing", "gap", "before_ack", "outputs", "seq", "wrap", "zero"])
def test_stop_pair_required(peers, operator_exe, tmp_path, case):
    _, esp = peers
    with page(operator_exe, tmp_path) as js:
        begin(js, esp)
        ack(js)
        p = dict(stage=2, stm=11, stop=4167, ack=0, first=0, second=0)
        if case == "wrap":
            p["ack"] = 0xffffffff-70
        x = dict(esp.last_view, owner=1, sel=1, k44=0, phase="LINK_STOP", echoes=45, proof47=p)
        feed(js, x)
        assert "표본 확인 중" in js("label()")
        p.update(stage=3, first=0xffffffff-60 if case == "wrap" else 30)
        p["second"] = (p["first"]+100) & 0xffffffff
        x["phase"] = "LINK_OK"
        if case == "missing":
            del x["proof47"]
        elif case == "gap":
            p["second"] += 1
        elif case == "before_ack":
            p.update(first=0xffffffff, second=99)
        elif case == "seq":
            p["stop"] += 1
        elif case == "outputs":
            x["rc"] = 1
        feed(js, x)
        row, = export(js)
        if case in ("wrap", "zero"):
            assert row["end"] == "complete" and row["proof"] == p
        else:
            assert row["end"] == "bad_proof" and "미확인" in js("label()")


@pytest.mark.parametrize("fault,stage", [("no_echo", 3), ("no_stop_ack", 1), ("no_stop_tel", 2)])
def test_automatic_stop(peers, operator_exe, tmp_path, fault, stage):
    with page(operator_exe, tmp_path) as js:
        _, _, view = chain(*peers, "L", fault, browser=js)
        row, = export(js)
        assert row["trigger"] is None and row["reason"] == view["reason"] != ""
        assert row["proof"]["stage"] == stage
        assert row["end"] == ("aborted" if stage == 3 else "unconfirmed")
        assert row["proof"]["first"] == (view["proof47"]["first"] if stage == 3 else None)
        if stage == 1:
            assert row["proof"]["ack"] is None


@pytest.mark.parametrize("cause", ["ack_timeout", "stale", "state_timeout"])
def test_automatic_browser_stop(peers, operator_exe, tmp_path, cause):
    _, esp = peers
    with page(operator_exe, tmp_path) as js:
        begin(js, esp)
        if cause == "ack_timeout":
            js("clock=420")
            feed(js, dict(esp.last_view, owner=1, sel=1, k44=0, phase="LINK", echoes=2))
        js("clock="+("820" if cause == "state_timeout" else "470"))
        feed(js, dict(esp.last_view, owner=1, sel=1, k44=0, phase="LINK", echoes=3))
        js("peer.onclose()")
        row, = export(js)
        if cause == "state_timeout":
            assert not js("sent.length") and row["end"] == cause
        else:
            assert js("sent.splice(0)") == ["BV,RELEASE,b=99,s=1,q=2,sel=1"]
            assert row["trigger"] == cause and row["end"] == "close"
        assert row["proof"] is None and row["accepted"] is None


def test_persist_without_replay_and_quota(peers, operator_exe, tmp_path, monkeypatch):
    # The standard data: fixture deliberately has no storage. Give this test
    # a real persistent origin inside a disposable Chrome profile.
    path = tmp_path/"page.html"

    def load(chrome, html):
        path.write_text(html)
        chrome.call("Page.navigate", url=path.as_uri())
        deadline = time.monotonic()+7
        while chrome.read().get("method") != "Page.loadEventFired":
            assert time.monotonic() < deadline

    monkeypatch.setattr(c25.Chrome, "page", load)
    _, esp = peers
    with page(operator_exe, tmp_path) as js:
        assert "자동 저장" in js("store47.textContent")
        js("localStorage.setItem('tmr.link.c47',JSON.stringify(Array.from({length:20},"
           "(_,i)=>({schema:47,summary:'<b>'+i+'</b>'}))))")
        begin(js, esp)
        ack(js, 1, False)
        assert js("JSON.parse(localStorage.getItem('tmr.link.c47')).length") == 20
        js.__self__.page(path.read_text())
        assert js("peer.onopen();sent.splice(0)") == ["HELLO"]
        assert js("test44L.disabled && test44R.disabled && !rows47.children.length")
        rows = export(js)
        assert len(rows) == 20 and rows[0]["summary"] == "<b>1</b>" and rows[-1]["end"] == "reject"
        js("Storage.prototype.setItem=()=>{throw Error('quota')}")
        begin(js, esp, True)
        js("stop44.click()")
        assert "이 탭에만" in js("store47.textContent")
        assert export(js)[-1]["end"] == "button" and not js("sent.length")


def test_served_page(operator_exe):
    import os
    from hashlib import sha256
    html = c25.invoke(operator_exe, "", "page").encode()
    assert b"<title>TMR 176 " in html and b"connectPreview();" in html
    assert b"tmr.link.c47" in html and b"C-47" in html and b"C-44.1" not in html
    binary = os.getenv("TMR_C47_BIN")
    if binary:
        for path in (Path(binary), Path(binary).with_suffix(".elf")):
            data = path.read_bytes()
            assert html + b"\0" in data and b'"proof47":{"stage":%u' in data
            print(path.name, len(data), sha256(data).hexdigest())
        print("PAGE", len(html), sha256(html).hexdigest())
