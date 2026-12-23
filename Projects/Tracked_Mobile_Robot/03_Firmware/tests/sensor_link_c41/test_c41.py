"""C-41 host simulations using production UARTs and a local browser. Run via check.py."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sensor_drive_c38"))
import test_c38 as prior
from test_c38 import c25
from adc_link_host import adc_host

pytestmark = pytest.mark.skipif(not prior.SENSOR_ONLY, reason="apply guide with sensor_link_c41/check.py")
START = ["@500", "@600", "ACK,seq=70,type=DISARM,t_ms=500", "PONG,seq=71,t_ms=510"]
TEL = c25.tel


@pytest.fixture(scope="module")
def board():
    with adc_host(c25.CORE, HERE / "stm.c") as exe:
        yield exe


@pytest.fixture(scope="module")
def web(tmp_path_factory):
    pc = c25.pc
    root = tmp_path_factory.mktemp("c41")
    src = pc.ESP.read_text()
    unit = pc.native(src, pc.owner.host(src), preview=False)
    unit = unit[:unit.index("static void reset_fixture(void)")]
    unit = unit.replace("#define httpd_resp_set_type",
        "#define httpd_resp_send_chunk(a,b,c) ((void)(b), ESP_OK)\n#define httpd_resp_set_type")
    (root/"main.c").write_text(unit + (HERE/"esp.c").read_text())
    subprocess.run([*c25.FLAGS, "-Wno-unused-function", "-I", pc.ESP.parent,
                    "-I", c25.HERE, root/"main.c", *sorted(pc.ESP.parent.glob("wifi_control_*.c")),
                    "-o", root/"peer"], check=True, timeout=25)
    return root/"peer"


def run(exe, lines):
    return c25.invoke(exe, "\n".join(lines+["?"])+"\n").splitlines()


def status(exe, lines):
    data = run(exe, lines)
    state = json.loads(data[-1])
    assert state["pair41"]["drive"] is False
    return [s for s in data if s.startswith("E41,")], state


def msg(ms, boot=11, esp=0, n=0, side="S"):
    return f"{side}41,SENSOR,{boot:08X},{ms:08X},{esp:08X},{n:08X}"


def select(rows, prefix):
    return [s for s in rows if s.startswith(prefix)]


def test_handshake_across_hosts(board, web):
    first = ["@100", "#", "DISARM,seq=70", "PING,seq=71"]
    rows = run(board, first)
    hello, = select(rows, "S41,")
    boot = int(hello.split(",")[2], 16)
    assert hello == msg(100, boot)
    ack, = select(rows, "ACK,")
    pong, = select(rows, "PONG,")
    peer = ["@500", "@600", ack, pong, TEL(100), hello]
    replies, state = status(web, peer)
    assert state["startup_state"] == "READY" and state["pair41"]["state"] == "CHECK"
    assert replies == [msg(100, boot, 99, 1, "E")]
    second = first+["@110", replies[-1], "@300"]
    rows = run(board, second)
    assert f"peer={boot},300,99,1,err=0,last=71" in rows
    echo = select(rows, "S41,")[-1]
    assert echo == msg(300, boot, 99, 1)
    peer += ["@800", TEL(300), echo]
    replies, state = status(web, peer)
    assert replies[-1] == msg(300, boot, 99, 2, "E")
    assert state["pair41"] == dict(mode="SENSOR", state="MATCH", stm=boot, ms=300, age_ms=0, drive=False)
    rows = run(board, second+["@310", replies[-1], "@500"])
    assert select(rows, "S41,")[-1] == msg(500, boot, 99, 2)


def connected():
    return START+[TEL(100), msg(100), "@800", TEL(300), msg(300, esp=99, n=1)]


@pytest.mark.parametrize("start", [[], ["@500"], ["@500", "@600"]])
def test_no_echo_before_startup(web, start):
    frames, state = status(web, start+[TEL(), msg(100)])
    assert frames == [] and state["pair41"]["state"] == "STARTUP"


def test_old_firmware_both_directions(web, board):
    k1 = c25.k1(down=12590000, state="BOTH_HIGH")
    frames, row = status(web, START+[TEL(), k1, "@800", TEL(300)])
    assert frames == [] and row["startup_state"] == "READY"
    assert row["pair41"]["state"] == "WAIT" and row["k1"]["state"] == "BOTH_HIGH"
    trace = run(board, ["@100", "#", "PING,seq=42", "@300", "@500",
                        "ARM,seq=43", "CMD,seq=44,vx_mmps=100,w_mradps=0,timeout_ms=300",
                        "DISARM,seq=45"])
    assert select(trace, "PONG,seq=42,")
    assert len(select(trace, "S41,")) == 3
    assert all(h.endswith(",00000000,00000000") for h in select(trace, "S41,"))
    assert sum("SENSOR_LINK_ONLY" in line for line in trace) == 2
    assert select(trace, "ACK,seq=45,type=DISARM,")


@pytest.mark.parametrize("plan", [prior.AIR, prior.GROUND])
@pytest.mark.parametrize("paired", [True, False])
def test_read_only_even_when_disarmed_and_high(web, plan, paired):
    pre = connected() if paired else START
    lines = pre + [TEL(400).replace("FAULT", "DISARMED").replace("ESTOP_ACTIVE", "DISARM"),
                   c25.k1(4, 400, 12590000, 12590000, "BOTH_HIGH"), "+"+plan]
    trace = run(web, lines)
    snapshot = json.loads(select(trace, "bench=")[0][6:])
    row = json.loads(trace[-1])
    assert snapshot["phase"] == "WAIT"
    assert row["k1"]["state"] == "BOTH_HIGH" and row["state"] == "DISARMED"
    assert row["pair41"]["state"] == ("MATCH" if paired else "WAIT")
    assert not select(trace, "ARM,") and not select(trace, "CMD,")


@pytest.mark.parametrize("bad", [
    msg(500, esp=99, n=2).replace("SENSOR", "AS1"),
    msg(500, esp=99, n=2).replace("SENSOR", "SENS0R"),
    msg(500, esp=99, n=2) + ",1", msg(500, esp=99, n=2)[:-1],
    msg(500, esp=99, n=2).replace("0000000B", "0000000b"),
    msg(500, esp=99, n=2).replace(",", " ", 1), msg(500, 0, 99, 2),
    msg(500, esp=99, n=0), msg(500, esp=0, n=2), "S41",
])
def test_malformed_announcement_cancels_match(web, bad):
    frames, state = status(web, connected()+["@1000", TEL(500), bad])
    assert len(frames) == 2 and state["pair41"]["state"] == "FORMAT"


@pytest.mark.parametrize("end,why", [
    (["@1000", TEL(500), msg(500, esp=99, n=1)], "MISMATCH"),
    (["@1000", TEL(500), msg(500, esp=98, n=2)], "MISMATCH"),
    (["@1000", TEL(500), msg(500, esp=99, n=3)], "MISMATCH"),
    ([msg(300, esp=99, n=1)], "ORDER"),
    ([msg(299, esp=99, n=2)], "ORDER"),
    ([msg(550, esp=99, n=2)], "STALE"),
    (["@1050"], "STALE"),
    (["@1100", TEL(500)], "STALE"),
    (["@1100", TEL(500), msg(500, esp=99, n=2)], "STALE"),
    (["@1000", TEL(10), msg(10, 12), "@1200", TEL(210), msg(210, 12)], "RESTART"),
    (["@1000", TEL(500), msg(500, 12), msg(501)], "RESTART"),
    (["S41,\x01"], "RX"), (["Z"*650], "RX"),
    (["%", msg(400, esp=99, n=4294967295)], "EXHAUSTED"),
    (["~"+msg(400, esp=99, n=2), "@850"], "CANCEL"),
])
def test_bad_or_late_response(web, end, why):
    frames, row = status(web, connected()+end)
    assert len(frames) == 2 and row["pair41"]["state"] == why


def test_queued_probe_cannot_overtake_stop(web):
    rows = run(web, START+[TEL(), "~"+msg(100), "#"])
    assert len(select(rows, "DISARM,")) == 2
    assert not select(rows, "E41,")
    assert json.loads(rows[-1])["pair41"]["state"] == "CANCEL"


def test_short_write_is_never_an_echo(web):
    _, row = status(web, START+[TEL(), "!", msg(100)])
    assert row["pair41"]["state"] == "TX"


def test_clock_wrap(web):
    replies, row = status(web, START+[TEL(4294967200), msg(4294967200),
                                     "@800", TEL(104), msg(104, esp=99, n=1)])
    assert row["pair41"]["state"] == "MATCH" and len(replies)==2


def test_clean_retry_after_lost_echo(web):
    replies, row = status(web, connected()+["@1000", TEL(500), msg(500), "@1200",
                                            TEL(700), msg(700, esp=99, n=3)])
    assert len(replies)==4 and row["pair41"]["state"] == "MATCH"


@pytest.mark.parametrize("case", ["boot", "tick", "age", "short", "mode", "zero",
                                 "replay", "foreign", "after_disarm", "timeout"])
def test_stm_rejects_stale_or_forged_confirmations(board, case):
    pre = ["@100", "#", "PING,seq=7"]
    boot = int(select(run(board, pre), "S41,")[0].split(",")[2], 16)
    reply = msg(100, boot, 99, 1, "E")
    cases = {
        "boot": [msg(100, boot+1, 99, 1, "E")],
        "tick": [msg(99, boot, 99, 1, "E")],
        "age": ["@250", reply],
        "short": [reply[:-1]],
        "mode": [reply.replace("SENSOR", "GROUND")],
        "zero": [msg(100, boot, 0, 0, "E")],
        "replay": [reply, reply],
        "foreign": [reply, "@300", msg(300, boot, 98, 2, "E")],
        "after_disarm": ["DISARM,seq=8", reply],
        "timeout": [reply, "@600"],
    }
    rows = run(board, pre+cases[case])
    assert ",0,0,err=" in select(rows, "peer=")[-1]


def test_stm_reply_deadline_and_disarm_priority(board):
    pre = ["@100", "#", "PING,seq=7"]
    boot = int(select(run(board, pre), "S41,")[0].split(",")[2], 16)
    rows = run(board, pre+["@249", msg(100, boot, 99, 1, "E")])
    assert f"peer={boot},100,99,1,err=0,last=7" in rows
    rows = run(board, pre+["@249", msg(100, boot, 99, 1, "E"), "DISARM,seq=18", "@300"])
    assert select(rows, "ACK,seq=18,type=DISARM,")
    assert select(rows, "S41,")[-1] == msg(300, boot)


def test_panel_shows_read_only_and_ages_out(web, tmp_path):
    page = c25.invoke(web, "", "page")
    _, row = status(web, connected())
    stub = """<script>
    window.sent=[];
    window.WebSocket=class {
      static OPEN=1;
      constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(s){sent.push(s)} close(){}
    };
    window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    window.view=()=>document.getElementById('k-link').textContent;
    </script>"""
    with c25.Chrome(tmp_path) as chrome:
        chrome.page(page.replace("<script>", stub+"<script>", 1))
        chrome.resize(360, 820)
        js = chrome.evaluate
        line = js(f"peer.onopen();feed({json.dumps(row)});view()")
        assert "구동 차단" in line and "양쪽 확인" in line and "STM 11 / ESP 99" in line
        assert js("document.querySelector('#k1').scrollWidth<=document.querySelector('#k1').clientWidth")
        assert js("sent.every(s=>s==='HELLO')")
        import time
        time.sleep(.34)
        assert "양쪽 확인" not in js("view()")
        assert "양쪽 확인" not in js(f"feed({json.dumps(row)});view()")


def test_stm_stop_already_in_ring_precedes_new_offer(board):
    rows = run(board, ["@100", "#", "PING,seq=7", "!"])
    ack = select(rows, "ACK,seq=19,type=DISARM,")[0]
    offers = select(rows, "S41,")
    assert len(offers) == 2 and rows.index(ack) < rows.index(offers[1])


def test_stm_rejects_nul_byte(board):
    rows = run(board, ["@100", "#", "PING,seq=7", "%"])
    assert ",0,0,err=" in select(rows, "peer=")[-1]


def test_stm_offer_expiry_across_wrap(board):
    pre = ["@100", "#", "@4294967200", "PING,seq=7"]
    offer = select(run(board, pre), "S41,")[0]
    tag = int(offer.split(",")[2], 16)
    echo = msg(4294967200, tag, 99, 1, "E")
    rows = run(board, pre+["@53", echo, "@104"])
    assert select(rows, "S41,")[-1] == msg(104, tag, 99, 1)
    rows = run(board, pre+["@54", echo, "@104"])
    assert select(rows, "S41,")[-1] == msg(104, tag)


def test_mismatched_echo_does_not_erase_telemetry(web):
    _, row = status(web, connected()+[c25.k1(3,300), msg(310, esp=88, n=2)])
    assert row["pair41"]["state"] == "MISMATCH"
    assert row["k1"]["seq"] == 3 and row["startup_state"] == "READY"
    assert row["tel_count"] == 2 and row["err"] == 0
