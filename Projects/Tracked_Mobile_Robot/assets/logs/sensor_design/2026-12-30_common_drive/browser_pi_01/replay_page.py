"""Offline Chromium counterfactual. Replay only the recorded ACKs and views."""
from pathlib import Path
import json
import sys
from zipfile import ZipFile

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "03_Firmware/tests/track_183"))
from test_track183 import boards, bridge, c25, driver, gate, old, profile

MOCK = """<script>
window.clock=1000;
Object.defineProperty(performance,'now',{value:()=>clock});
window.sent=[];
window.WebSocket=class{
  constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
  send(s){sent.push([clock-1000,s])} close(){this.readyState=3}
};
window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
</script>"""


@pytest.mark.parametrize("wait", [75, 50])
def test_update_interval(boards, bridge, tmp_path, wait):
    with ZipFile(HERE / "capture.zip") as z:
        web = json.loads(z.read("TMR_TRK183_1798639435577.json"))
    ready = old.snapshot(boards[1], 861)
    ready.update(boot=web["boot"], session=web["session"], k44=329)
    page = c25.invoke(bridge, "", "page")
    # Only the DV1 branch. Do not change the TX1 interval.
    markers = [f"now()-sentAt>={n}){{" for n in (75, 50)]
    marker, = [m for m in markers if m in page]
    assert page.count(marker) == 1
    page = page.replace(marker, f"now()-sentAt>={wait}){{")
    with c25.Chrome(tmp_path) as c:
        c.page(page.replace("<script>", MOCK + "<script>", 1))
        js = c.evaluate
        js(f"feed({json.dumps(ready)});const setup={json.dumps(web['settings'])};"
           "inputs.forEach(a=>a.value=setup[a.id]);tuning=setup.tuning;draw();check.click();arm.click()")
        c.key("KeyG")
        for event in web["events"]:
            # End at the original last send. No ACK was captured for q5.
            # Do not extrapolate browser timers or a changed controller response.
            if event["ms"] > 430:
                break
            if event["kind"] in ("state", "ack", "status"):
                js(f"clock=1000+{event['ms']};feed({json.dumps(event['data'])})")
        sent = js("sent")
        assert sent[0][1].endswith(",v=" + web["planWire"])
        assert all(frame.startswith("BV,DV1_SET,") for _,frame in sent[1:])
        if wait == 75:
            assert [frame for _,frame in sent] == [
                e["data"]["frame"] for e in web["events"] if e["kind"] == "request"]
        print("wait",wait,"SET ms",[t for t,_ in sent[1:]])
        assert [t for t,_ in sent[1:]] == ([120,196,300,430] if wait == 75 else [120,196,262,370])
