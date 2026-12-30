"""PC only. Exercise the shipped page against the second recorded failure."""
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import pytest

from test_track183 import boards, bridge, c25, driver, gate, old, profile


HERE = Path(__file__).resolve().parent
LOG = HERE.parents[2] / "assets/logs/sensor_design/2026-12-30_common_drive"
MOCK = """<script>
window.clock=1000;
Object.defineProperty(performance,'now',{value:()=>clock});
window.setInterval=(fn,period)=>{if(period===25)window.pulse=fn};
window.sent=[];
window.WebSocket=class{
  constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
  send(s){sent.push([clock-1000,s])} close(){this.readyState=3}
};
window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
</script>"""


@pytest.fixture
def pending(boards, bridge, tmp_path):
    with ZipFile(LOG / "browser_pi_02/capture.zip") as z:
        name, = [n for n in z.namelist() if n.startswith("TMR_") and n.endswith(".json")]
        web = json.loads(z.read(name))
    events = web["events"]
    ready = old.snapshot(boards[1], 861)
    commands = [e for e in events if e["kind"] == "request"]
    assert ",k=183," in commands[0]["data"]["frame"]
    ready.update(boot=web["boot"], session=web["session"], k44=183)
    page = c25.invoke(bridge, "", "page")
    with c25.Chrome(tmp_path) as c:
        c.page(page.replace("<script>", MOCK + "<script>", 1))
        js = c.evaluate
        js(f"feed({json.dumps(ready)});const setup={json.dumps(web['settings'])};"
           "inputs.forEach(a=>a.value=setup[a.id]);tuning=setup.tuning;draw();check.click();arm.click()")
        js("clock=1001")
        c.key("KeyG")
        for event in events:
            if event["ms"] > 352:
                break
            if event["kind"] in ("ack", "state", "status"):
                js(f"clock=1000+{event['ms']};feed({json.dumps(event['data'])})")
        assert js("sent") == [[x["ms"], x["data"]["frame"]] for x in commands[:5]]
        ack, = [x["data"] for x in events if x["ms"] == 399 and x["kind"] == "ack"]
        assert ack["q"] == 5 and js("view.k44") == 188
        js(f"window.ack5={json.dumps(ack)};window.link=view")
        yield c, commands[5]


def test_saved_ack_uses_pending_ticket(pending):
    c, original = pending
    assert original["ms"] == 419 and ",k=189," in original["data"]["frame"]
    c.evaluate("clock=1399;feed(ack5)")
    assert c.evaluate("sent.slice(5)") == [[399, original["data"]["frame"].replace(",k=189,", ",k=188,")]]
    # The historical inputs end at the first divergence. Everything below is synthetic.
    c.evaluate("clock=1419;feed({...link,k44:189});clock=1450;pulse()")
    assert c.evaluate("sent.length") == 6  # still awaiting q6
    c.evaluate("feed({...ack5,q:6});clock=1501;feed({...link,k44:189});pulse()")
    assert c.evaluate("sent.length") == 7 and ",k=189," in c.evaluate("sent[6][1]")


def test_minimum_interval_and_latest_ticket(pending):
    c, _ = pending
    c.evaluate("clock=1360;feed({...link,k44:189});clock=1370;feed(ack5);clock=1379;pulse()")
    assert c.evaluate("sent.length") == 5
    c.evaluate("clock=1380;pulse();pulse()")
    assert c.evaluate("sent.length") == 6 and ",k=189," in c.evaluate("sent[5][1]")


@pytest.mark.parametrize("before", [
    "clock=1402",  # cached ticket is 50 ms old
    "feed({...link,k44:0})",
    "feed({...link,k44:187})",
    "feed({...link,k44:188})",  # duplicate cannot refresh the timestamp
    "feed({...link,phase:'LINK_STOP'})",
    "feed({...link,fresh:false})",
    "feed({...link,owner:0})",
    "check.checked=false",
    "dispatchEvent(new Event('blur'))",
    "ack5.accepted=false",
    "ack5.q++",
    "clock=1470;feed({...link,k44:189});clock=1480",  # ACK timeout
    "keyup",
])
def test_no_set_after_invalidation_or_stop(pending, before):
    c, _ = pending
    c.evaluate("clock=1399")
    if before == "keyup":
        c.key("KeyG", down=False)
    else:
        c.evaluate(before)
    c.evaluate("feed(ack5);clock+=25;pulse()")
    assert all("DV1_SET" not in s for _, s in c.evaluate("sent.slice(5)"))
    if before == "keyup":
        assert "RELEASE" in c.evaluate("sent[5][1]")


@pytest.mark.parametrize("sdk", [False, True], ids=["mock", "idf-6.0.2"])
def test_uart_event_order(tmp_path, sdk):
    esp = HERE.parents[1] / "esp32_wifi_link/main"
    exe = tmp_path / "events"
    flags = ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", esp, "-I", tmp_path]
    if sdk:
        # Same SDK function and mocked ring as the old read-wait experiment.
        from hashlib import sha256
        uart = Path.home() / ".espressif/v6.0.2/esp-idf/components/esp_driver_uart/src/uart.c"
        if not uart.is_file():
            pytest.skip("Optional comparison with the installed ESP-IDF UART driver")
        raw = uart.read_bytes()
        assert sha256(raw).hexdigest() == "c5b9db893dbefb4f0b2e2ee2eaae12625e842a646b597994f511217efec81018"
        source = raw.decode()
        start = source.index("int uart_read_bytes(")
        (tmp_path / "read.inc").write_text(source[start:source.index("\n}", start)+2])
        host = (LOG / "dispatch_timing/read_wait.c").read_text()
        (tmp_path / "sdk_read_host.inc").write_text(host[:host.index("static unsigned probe(")])
        flags += ["-DSDK_READ"]
    subprocess.run([*flags, HERE / "drive_wake_host.c", "-o", exe], check=True)
    subprocess.run([exe], check=True, timeout=5)
