"""Replay TRK183 terminal frames in the host ESP32 and offline Chromium."""
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from test_track183 import boards, bridge, c25, driver, gate, old, profile, run, value
from wifi183 import crc

ROOT = Path(__file__).resolve().parents[3]
ESP = ROOT / "03_Firmware/esp32_wifi_link/main"
PIVOTS = ROOT / "assets/logs/sensor_design/2026-12-29_sensor_link_183/pivot_video"
pytestmark = pytest.mark.skipif(
    "function readEnd(" not in (ESP / "ui/track_control_page.inc").read_text()
    and "R183," not in (ESP / "bench/bench_web.inc").read_text(),
    reason="TRK183 stop_result.md has not been entered yet")


def wire(body):
    return f"{body},{crc(body)}"


@pytest.mark.parametrize("fault", ["", "stop_ack"])
def test_result_does_not_prove_stop(boards, fault):
    state, _, _, row = run(boards, value(seconds=1), stop=2400, fault=fault)
    proof = state["proof47"]
    assert state["r183"] == wire(f"R183,{proof['stm']},{row}")
    assert "reason=time," in row and state["reason"] == "new_offer"
    assert (state["phase"] == "LINK_UNCONFIRMED") == bool(fault)
    assert (proof["stage"] == 3) == (not fault)
    assert len(json.dumps(state, separators=(",", ":"))) < 736


def test_only_same_trial_for_owner(boards):
    stm, esp = boards
    reports = []

    def delay(t, line="."):
        if line.startswith("R183,"):
            reports.append(line)
            return []
        return esp(t, line)

    state, _, _, row = run((stm, delay), value(seconds=1), stop=2400)
    assert "r183" not in state and state["proof47"]["stage"] == 3
    t = stm.ended + 550
    base, boot = state["start67"]["base"], state["proof47"]["stm"]
    body = f"R183,{boot},{row}"
    assert reports == [wire(body)]
    for invalid in (wire(body.replace(f"R183,{boot},", f"R183,{boot}0,")),
                    wire(body.replace(f"base={base},", f"base={base}0,")),
                    wire(body.replace("time", 'ti"me')),
                    wire(body).replace("time", "late")):
        t += 1
        esp(t, invalid)
        snapshot = old.snapshot(esp, t)
        assert "r183" not in snapshot and snapshot["proof47"] == state["proof47"]
    esp(t + 1, reports[0])
    assert old.snapshot(esp, t + 2)["r183"] == reports[0]
    assert "r183" not in old.snapshot(esp, t + 3, 2)


@pytest.fixture(scope="module")
def pivots():
    with ZipFile(PIVOTS / "capture.zip") as archive:
        frames = [line.split(",", 2)[2] for raw in archive.open("wifi/wire.jsonl")
                  if b",R183," in raw for line in json.loads(raw)["body"].splitlines()
                  if ",R183," in line]
    states = []
    for path in sorted(PIVOTS.glob("TMR_TRK183_*.json")):
        data = json.loads(path.read_text())
        state = [e["data"] for e in data["events"] if e["kind"] == "state"][-1]
        assert state["reason"] == "new_offer" and "r183" not in state
        prefix = f"R183,{state['proof47']['stm']},TRK183,base={state['start67']['base']},"
        frame, = [line for line in frames if line.startswith(prefix)]
        states.append(dict(state, r183=frame))
    assert len(states) == 2
    return states


@pytest.fixture
def browser(bridge, tmp_path):
    page = c25.invoke(bridge, "", "page")
    mock = """<script>
    window.sent=[];window.WebSocket=class{
      constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(s){sent.push(s)} close(){this.readyState=3}
    };
    window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    window.endTrial=x=>{
      epoch={boot:x.boot,session:x.session,target:x.target};
      record={...epoch,events:[]};begin=at=performance.now();
      live=ending=true;held=done=false;stopAt=at;feed(x);
    };
    URL.createObjectURL=b=>{window.saved=b;return 'blob:offline'};
    HTMLAnchorElement.prototype.click=()=>{};
    </script>"""
    with c25.Chrome(tmp_path) as c:
        c.page(page.replace("<script>", mock+"<script>", 1))
        c.resize(360, 820)
        yield c.evaluate


@pytest.mark.parametrize("index,reason,ms,title", [
    (0, "apply_late", 370, "출력 갱신 지연"), (1, "time", 2000, "설정 시간 도달")])
def test_film_replay_and_json(browser, pivots, index, reason, ms, title):
    js, x = browser, pivots[index]
    js(f"endTrial({json.dumps(x)});el('save').click()")
    result = f"STM32 {title} · {ms} ms · 정지 확인"
    assert js("result.textContent") == result
    assert js("detail.textContent").startswith(f"STM32 {reason} · ESP32 new_offer")
    assert js("document.documentElement.scrollWidth<=innerWidth")
    assert js("record.stopConfirmed && !el('next').disabled && !sent.length")
    data = js("saved.text().then(JSON.parse)")
    assert data["result"] == result and data["espReason"] == "new_offer"
    assert data["stmResult"]["raw"] == x["r183"]
    assert data["stmResult"]["reason"] == reason and data["stmResult"]["pwmMs"] == ms
    assert data["stopConfirmed"] and data["events"][-1]["data"]["text"] == result


@pytest.mark.parametrize("confirmed", [True, False])
def test_late_result_never_changes_stop(browser, pivots, confirmed):
    js = browser
    x = pivots[0].copy()
    if not confirmed:
        x.update(phase="LINK_UNCONFIRMED", proof47=dict(x["proof47"], stage=2))
    js(f"endTrial({json.dumps(dict(x, r183=None))})")
    assert "종료 사유 미확인" in js("result.textContent")
    for bad in (dict(x, owner=2), dict(x, boot=7), dict(x, session=2),
                dict(x, r183=pivots[1]["r183"]), dict(x, r183=x["r183"][:-1]+"0")):
        js(f"feed({json.dumps(bad)})")
        assert js("record.stmResult===null")
    js(f"feed({json.dumps(x)});feed({json.dumps(x)})")
    assert js("record.stmResult.reason") == "apply_late"
    assert js("record.stopConfirmed") is confirmed
    assert js("el('next').disabled") is not confirmed
    assert js("record.events.map(e=>e.kind)") == ["state", "end", "stm_result"]
    assert js("!sent.length && arm.disabled")
    assert js("result.textContent").endswith("정지 확인" if confirmed else "정지 미확인")


def test_proof_and_result_independent(browser, pivots):
    js, x = browser, pivots[0]
    proof = x["proof47"]
    bad = dict(x, proof47=dict(proof, second=proof["second"] + 1))
    js(f"endTrial({json.dumps(bad)})")
    assert js("record.stmResult.pwmMs===370 && !record.stopConfirmed && el('next').disabled")
    body = x["r183"][:-5]
    for invalid in (x["r183"].replace("late", "xxxx"),
                    wire(body.replace("phase=5", "phase=4")),
                    wire(body.replace("end=113662", "end=113663")),
                    wire(body.replace("dl=153", "dl=2100")),
                    wire(body.replace("l=151", "l=901")),
                    wire(body.replace("base=2131600825", "base=2131600826"))):
        js(f"endTrial({json.dumps(dict(x, r183=invalid))})")
        assert js("record.stmResult===null && record.stopConfirmed && !el('next').disabled")
    prefix = body.split("phase=")[0]
    for row, ms in [("phase=2,on=0,off=0,end=20,reason=cancel,changes=0,l=0,r=0,dl=0,dr=0", 0),
                    ("phase=5,on=4294967290,off=4,end=4,reason=time,changes=0,l=1,r=0,dl=1,dr=0", 10)]:
        js(f"endTrial({json.dumps(dict(x, r183=wire(prefix + row)))})")
        assert js("record.stmResult.pwmMs") == ms
    assert js("!sent.length")


@pytest.mark.parametrize("event", ["lost()", "stopAt=now()-1201;tick()"])
def test_timeout_never_uses_previous_terminal_view(browser, pivots, event):
    js = browser
    js(f"endTrial({json.dumps(pivots[0])})")
    js("done=false;ending=true;record={events:[]};" + event)
    js(f"feed({json.dumps(pivots[0])})")
    assert js("!record.stmResult && !record.stopConfirmed && el('next').disabled")
    assert "정지 미확인" in js("result.textContent")
    assert js("!sent.length")
