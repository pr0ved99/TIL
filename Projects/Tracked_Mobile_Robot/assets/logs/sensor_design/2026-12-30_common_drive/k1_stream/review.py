"""Read the archived records offline. Optional --bin replays the installed page locally."""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[4]
sys.path.insert(0, str(PROJECT / "04_PC_Serial_Control/tools"))
from monitor_wifi183 import History, consume


def rows(z, path):
    with z.open(path) as data:
        return [json.loads(line) for line in data]


def replay(z, path):
    history = History()
    errors = []
    for row in rows(z, path):
        before = history.errors
        consume(history, row)
        if history.errors > before:
            errors.append((row["at"], history.problem))
    assert not history.trials and history.missing == history.before_start
    assert all(r['left_pwm_permille'] == r['right_pwm_permille'] == 0 for r in history.rows)
    print(path, len(history.rows), "TEL, no PWM, invalid events", errors)
    return history.rows


def check(z):
    raw = re.findall(rb'^K1,seq=(\d+),ms=(\d+),valid=(\d+)', z.read('usb/raw.bin'), re.M)
    start = max(i for i, (seq, _, _) in enumerate(raw) if seq == b'1')
    assert [(int(q), int(t), int(v)) for q, t, v in raw[start:]] == [
        (q, 234 + q * 100, 1) for q in range(1, 1540)]
    print("STM32 USB 1539 consecutive valid samples at 100 ms")
    statuses = [s for s in rows(z, "usb/status.jsonl") if s["boot_id"] == 1519477193]
    assert all(s["k1"]["valid"] and s["k1"]["age_ms"] <= 100 for s in statuses)
    times = [datetime.fromisoformat(s["local_time"]) for s in statuses]
    print("HTTP status", len(times), "gaps >=300 ms",
          [round((b-a).total_seconds()*1000) for a, b in zip(times, times[1:]) if (b-a).total_seconds() >= .3])
    reboot = [r for r in replay(z, "wifi/wire.jsonl") if r["esp_boot"] == 1519477193]
    assert len(reboot) == 2718 and all(b["ms"]-a["ms"] == 100 for a, b in zip(reboot, reboot[1:]))
    print("After reboot", Counter(r["k1"] for r in reboot))
    for group in ("compare", "shared"):
        ports = [s.split() for s in z.read(group+"/ports.tsv").decode().splitlines()]
        print(group, Counter((path, port) for _, path, port in ports))
    assert len(set(p for _, _, p in ports)) == 1
    assert not z.read("compare/socket.jsonl") and b"ConnectionClosed" in z.read("compare/error.txt")
    assert not z.read("shared/wifi.log")
    assert len(replay(z, "shared/wire.jsonl")) == 1041
    data = rows(z, "shared/socket.jsonl")
    views = [r["x"] for r in data if r["x"].get("kind") == "pv_state"]
    assert len(views) == 1661 and all(x["phase"] == "WAIT" and x["owner"] == x["ticket"] == 0 for x in views)
    frames = [(r["t"], r["x"]) for r in data if "k1" in r["x"]]
    assert len(frames) == 1662 and all(x["reason"] == "ESTOP_ACTIVE" and x["pair41"]["state"] == "MATCH"
                                       and x["k1"]["state"] == "BOTH_LOW" for _, x in frames)
    print("WS", len(frames), "max gap ms", max(b[0]-a[0] for a,b in zip(frames, frames[1:])))
    return frames


def replay_panel(binary, frames):
    sys.path.insert(0, str(PROJECT / "03_Firmware/tests/esp_duty_browser_candidate"))
    from browser import Chrome
    page = binary.read_bytes()[84312:84312+46863]
    assert sha256(page).hexdigest() == '73a719d775521564a78f3534d9346d282c05ab95455f040b0fd1f298ee60c85f'
    clock="""<script>
    window.WebSocket=class{constructor(){window.wsFake=this} close(){} send(s){throw Error(s)}};
    window.tm=0;window.ident=0;window.pending=new Map();
    Object.defineProperty(performance,'now',{value:()=>tm});
    window.setTimeout=(f,t)=>{pending.set(++ident,[tm+t,f]);return ident};
    window.clearTimeout=k=>pending.delete(k);
    window.setInterval=()=>0;
    window.gaps=0;
    window.step=t=>{
      tm=t;
      for(const [id,[limit,call]] of pending){
        if(limit<=tm){
          pending.delete(id); call();
          if(document.getElementById('k-info').textContent==='표본 갱신 중단')gaps++;
        }
      }
    };
    window.label=()=>['k-state','k-info'].map(id=>document.getElementById(id).textContent);
    window.feedList=rows=>{for(const [ms,x] of rows){step(ms);wsFake.onmessage({data:JSON.stringify(x)})}};
    </script>"""
    with tempfile.TemporaryDirectory() as tmp, Chrome(Path(tmp)) as c:
        c.page(page.decode().replace('<script>', clock+'<script>', 1))
        for i in range(0, len(frames), 50):
            c.evaluate("feedList("+json.dumps(frames[i:i+50])+")")
        print(c.version, "K1 timer expirations", c.evaluate("gaps"))
        assert c.evaluate("gaps") == 0
        assert c.evaluate("step(tm+301);label()") == ['측정 불가', '표본 갱신 중단']
        print("301 ms gap reproduced warning")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", type=Path, help="installed ESP32 BIN from 2026-12-30")
    args = parser.parse_args()
    with ZipFile(HERE/"capture.zip") as capture:
        frames = check(capture)
    if args.bin:
        replay_panel(args.bin, frames)
