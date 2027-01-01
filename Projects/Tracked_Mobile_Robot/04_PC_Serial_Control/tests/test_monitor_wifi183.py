"""Read-only Wi-Fi recorder, loss boundaries and browser replay on the PC."""
import csv
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
import json
from pathlib import Path
from queue import SimpleQueue
import subprocess
import sys
from threading import Event, Thread
import time
from zipfile import ZipFile

import pytest

PC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PC/"tools"))
import monitor_c46 as mon
import monitor_wifi183 as live
from wifi183 import History, crc, COLUMNS

AT = "2026-12-29T01:29:30.230+09:00"
K = "K1,seq=1,ms=100,valid=1,j7_uv=2000,j8_uv=1300,state=BOTH_LOW,reason=-"
GYRO = "IMU_GYRO,rx_ms=95,seq=55,x_mrad_s=1,y_mrad_s=2,z_mrad_s=-3"


def tel(ms=100, stm=55, enc=1, pair="MATCH"):
    return (f"T,{stm},READY,{pair},{ms},FAULT,ESTOP_ACTIVE,1,100,0,0,"
            f"{enc},{ms},0,0,0,-9223372036854775808,1,0,7")


def seal(text):
    return text + "," + crc(text)


ADC = seal("D183,55,1,100,204800,204700,150000,1500,210000,209000,2,1,3,4,0")
END = seal("R183,55,TRK183,base=70,phase=5,on=20,off=90,end=90,reason=distance,"
           "changes=0,l=120,r=-120,dl=2099,dr=-1872")
PLAN = "TAUFR00000000012012000000005120120"
PROOF = f"P,55,70,11,3,4165,111,222,322,{PLAN}{crc(PLAN)},new_offer"


def page(*rows, start=1, boot=22, now=120, last=None, rx=110, first=1):
    if last is None:
        last = start+len(rows)-1
    return f"W183,1,{boot},{now},{first},{last}\n" + "".join(
        f"{i},{rx},{row}\n" for i, row in enumerate(rows, start))


def test_recovery_and_multipage():
    h = History()
    assert h.accept(page(K, GYRO, tel(), last=6), AT)
    assert h.url == "/api/track183?boot=22&after=3"
    assert "j3_v" not in h.rows[0]
    assert live.consume(h, {"error":"timeout"}) == (False, "timeout")
    assert not h.accept(page(ADC, END, PROOF, start=4), AT)
    assert not h.accept(page(ADC, END, PROOF, start=4), AT)
    r, = h.rows
    assert not h.missing and not h.errors
    assert r["j3_v"] > r["j4_v"] and r["j5_c"] < r["j6_c"]
    assert r["right_count"] == "-9223372036854775808" and r["z_dps"] < 0
    assert r["gd_reason"] == "distance" and r["proof_stage"] == 3
    assert r["esp_reason"] == "new_offer" and "j3_delta_a" not in r
    t, = h.trials.values()
    assert len(t["events"]) == 2 and t["esp_result"]["requested"]["seconds"] == 5


@pytest.mark.parametrize("body,targets", [
    (PLAN, [120, 120]),
    ("TGIFR12012025090090010020000300500", [300, 500]),
    ("VGIFR12012025090090010020000300500", [3000, 5000]),
    ("VGIFR12012025090090010020000800010", [8000, 100]),
    ("VAPXR00012025000090010000000000800", [0, 8000]),
])
def test_saved_targets_keep_wire_units_and_decode_cps(tmp_path, body, targets):
    wire = body + crc(body)
    h = History(tmp_path)
    h.accept(page(PROOF.replace(PLAN + crc(PLAN), wire)), AT)
    assert not h.errors, h.problem
    saved = json.loads((tmp_path / "trial-22-55-70.json").read_text())
    request = saved["esp_result"]["requested"]
    assert request["wire"] == wire
    assert request["targets"] == targets
    assert request["cap_pm"] == [int(body[14:17]), int(body[17:20])]


@pytest.mark.parametrize("body", [
    "VAUFR00000000012012000000005120120",  # PWM cannot use V
    "VGIFR12012025090090010020000009500",  # 90 CPS
    "VGIFR12012025090090010020000801500",  # 8,010 CPS
    "VAPXR00012025000090010000000010800",  # disabled side has a target
    "VAPXX00000025000000010000000000000",  # no active side
])
def test_invalid_speed_plan_is_not_saved(tmp_path, body):
    assert len(body) == 34
    h = History(tmp_path)
    h.accept(page(PROOF.replace(PLAN + crc(PLAN), body + crc(body)), tel()), AT)
    assert h.errors == 1 and not h.trials and not list(tmp_path.glob("trial-*.json"))
    assert h.rows[-1]["ms"] == 100


def test_gaps_boot_and_reset(tmp_path):
    h = History(tmp_path)
    h.accept(page(K, ADC, GYRO, tel(), END), AT)
    h.accept(page(tel(200), start=10, first=10, now=225, rx=220), AT)
    assert h.missing == 4 and h.segment == 2
    h.accept(page(tel(3, 56), start=11, now=300, rx=280), AT)
    assert h.segment == 3
    h.accept(page(tel(), END, boot=99), AT)
    assert h.segment == 4 and h.cursor == 2
    assert len(list(tmp_path.glob("trial-*.json"))) == 2
    for r in h.rows[1:]:
        assert not ({"j7_v","j3_v","gyro_ms"} & r.keys())
    assert "gd_reason" not in h.rows[1] and "gd_reason" not in h.rows[2]


@pytest.mark.parametrize("text", [ADC[:-2]+"ZZ", END+"9", PROOF[:-7]+",", "X,crc",
                                 "X,size", "K1,", "T,11", "IMU_GYRO,NaN", "D183,", "R183"])
def test_bad_events_advance_and_never_fake_measurements(text):
    h = History()
    h.accept(page(K, ADC, GYRO, tel(), text, tel(150, enc=0)), AT)
    assert h.errors == 1 and h.cursor == 6 and not h.trials
    assert not ({"j7_v", "left_cps", "gyro_ms", "j4_v"} & h.rows[-1].keys())


@pytest.mark.parametrize("broken", ["", "W183,1,33,10,1,1\n", page(tel())[:-1],
                                    page(tel(), rx=130), page(tel(), tel()).replace("2,110,", "3,110,"),
                                    page(tel(), boot=42).replace("W183,1,", "W183,2,")])
def test_bad_page_does_not_advance(broken):
    h = History()
    h.accept(page(tel()), AT)
    before = h.url
    with pytest.raises(ValueError):
        h.accept(broken, AT)
    assert h.url == before


def test_clocks_and_stale():
    h = History()
    view = live.WirelessDisplay()
    h.accept(page(tel(4294967240), K, ADC, tel()), AT)
    assert h.segment == 1 and "j3_v" in h.rows[-1]
    view.update(h, time.monotonic()-.6)
    h.accept(page(start=5, now=130), AT)
    view.update(h, time.monotonic())
    assert view.snapshot()["age"] >= 600
    h.accept(page(tel(400), start=5, now=450, rx=430), AT)
    assert "j3_v" not in h.rows[-1] and "j7_v" not in h.rows[-1]
    h.accept(page(start=1, boot=39), AT)
    view.update(h, time.monotonic())
    assert view.snapshot()["age"] is None


def test_critical_voltage_and_mismatched_sequences():
    h = History()
    h.accept(page(K.replace("seq=1","seq=3"), ADC, tel()), AT)
    assert "j7_v" in h.rows[0] and "j3_v" not in h.rows[0]
    h.accept(page("K1,seq=4,ms=200,valid=0,j7_uv=4294967295,j8_uv=4294967295,"
                  "state=INVALID,reason=missed_block", tel(210), start=4), AT)
    assert h.rows[-1]["k1_reason"] == "missed_block"
    assert "j7_v" not in h.rows[-1]


@pytest.mark.parametrize("failure", [None, "http", "short", "oversize"])
def test_shared_recorder_one_socket_and_recovery(tmp_path, failure):
    stop, inbox, seen = Event(), SimpleQueue(), []

    class FakeESP(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            seen.append((self.client_address, self.path))
            n = len(seen)
            code = 200
            if self.path == "/api/status":
                body = json.dumps({"source": "STM_UART", "n": n}).encode()
            elif n == 2:
                body = page(K, GYRO, ADC, tel(), PROOF, END).encode()
            elif n == 4 and failure:
                code = 503 if failure == "http" else 200
                body = b"x" * 3073 if failure == "oversize" else b"short"
            else:
                body = page(start=7).encode()
                stop.set()
            short = failure == "short" and n == 4
            self.send_response(code)
            self.send_header("Content-Length", str(len(body) + int(short)))
            self.end_headers()
            self.wfile.write(body)
            if short:
                self.close_connection = True

    with ThreadingHTTPServer(("127.0.0.1", 0), FakeESP) as server:
        Thread(target=server.serve_forever, args=(.02,), daemon=True).start()
        try:
            worker = Thread(target=live.poll_track183, args=(stop, inbox, tmp_path),
                            kwargs={"host": f"127.0.0.1:{server.server_port}"}, daemon=True)
            worker.start()
            worker.join(4)
            assert not worker.is_alive()
        finally:
            stop.set()
            server.shutdown()

    first = ["/api/status", "/api/track183?boot=0&after=0"]
    more = ["/api/status", "/api/track183?boot=22&after=6"]
    assert [path for _, path in seen] == first + more * (2 if failure else 1)
    assert len({addr for addr, _ in seen[:4]}) == 1
    if failure:
        assert seen[4][0] == seen[5][0] != seen[0][0]
    assert [inbox.get_nowait()["n"] for _ in seen[::2]] == list(range(1, len(seen), 2))
    assert inbox.empty()
    entries = [json.loads(row) for row in (tmp_path/"wire.jsonl").read_text().splitlines()]
    assert sum("error" in e for e in entries) == int(bool(failure))
    replayed = History()
    live.replay(replayed, tmp_path/"wire.jsonl")
    assert replayed.cursor == 6 and replayed.missing == replayed.errors == 0
    assert len(replayed.trials) == 1 and (tmp_path/"trial-22-55-70.json").is_file()


def test_local_http_record_and_offline_replay(tmp_path):
    paths = []
    class FakeESP(BaseHTTPRequestHandler):
        def do_GET(self):
            paths.append(self.path)
            body = page(K, GYRO, ADC, tel(), PROOF, END) if len(paths)==1 else page(start=7)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body.encode())
    with HTTPServer(("127.0.0.1", 0), FakeESP) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        cmd = [sys.executable, str(PC/"tools/monitor_wifi183.py")]
        try:
            subprocess.run([*cmd, str(tmp_path/"live"), "--host", f"127.0.0.1:{server.server_port}",
                            "--duration", "1", "--port", "0"], check=True, timeout=6)
        finally:
            server.shutdown()
    assert paths[0] == "/api/track183?boot=0&after=0"
    assert set(paths[1:]) == {"/api/track183?boot=22&after=6"}
    subprocess.run([*cmd, str(tmp_path/"offline"), "--replay",
                    str(tmp_path/"live/wire.jsonl")], check=True)
    for name in ("monitor.csv", "monitor_gyro.csv", "monitor.html", "trial-22-55-70.json"):
        assert (tmp_path/"live"/name).read_bytes() == (tmp_path/"offline"/name).read_bytes()
    with (tmp_path/"offline/monitor.csv").open(encoding="utf-8-sig") as stream:
        row, = csv.DictReader(stream)
        assert row["esp_reason"] == "new_offer" and row["gd_reason"] == "distance"


def test_real_usb_temperature_and_current_conversions():
    # Repackage the archived ADC fields only. No claim of a wireless bench test.
    archive = PC.parent/"assets/logs/sensor_design/2026-12-29_sensor_link_183/air_pivot_12/capture.zip"
    with ZipFile(archive) as z:
        data = z.read("raw.bin").splitlines(keepends=True)
    usb = mon.Monitor()
    complete = {}
    for line in data:
        row = usb.usb(AT, line)
        if line.startswith(b"CURRENT_ADC,"):
            current = [int(f.split(b"=")[1]) for f in line.split(b",")[1:-1]]
        if line.startswith(b"TEMP_AVG,"):
            temp = [int(f.split(b"=")[1]) for f in line.split(b",")[3:-1]]
            complete[current[0]] = (current, temp)
        if row and "temp_ms" in row and row["seq"] in complete:
            current, temp = complete[row["seq"]]
            if row["ms"] != current[1]:
                continue
            d = seal("D183,55,"+",".join(map(str, [*current,*temp,1,1,0,0,0])))
            k = K.replace("seq=1",f'seq={current[0]}').replace("ms=100",f'ms={current[1]}')
            h = History()
            h.accept(page(k, d, tel(row["ms"])), AT)
            assert not h.errors
            for key in ("j3_v","j4_v","j5_c","j6_c"):
                assert h.rows[-1][key] == row[key]
            return
    pytest.fail("no complete USB window")


def test_chrome(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PC.parent/"03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    h = History()
    h.accept(page(K, GYRO, tel(), ADC, END, PROOF), AT)
    with Chrome(tmp_path) as chrome:
        chrome.page(mon.page(h.rows, columns=COLUMNS))
        text = chrome.evaluate("document.body.innerText")
        assert "무선 기록" in text and "distance" in text and "정지 표본 확인" in text
        assert "new_offer" in text and "ESTOP_ACTIVE" in text
        assert "센서 출력만 표시" in text


@pytest.mark.parametrize("armed,reference,estimate", [(False,True,True), (True,True,False), (False,False,False)])
def test_same_boot_reference_only(armed, reference, estimate):
    h = History(idle_reference=reference)
    for n in range(1, 102):
        ms = n*100
        k = K.replace("seq=1", f"seq={n}").replace("ms=100", f"ms={ms}")
        v = 204800 if n <= 100 else 210000
        d = seal(f"D183,55,{n},{ms},{v},204700,150000,1500,210000,209000,2,1,3,4,0")
        t = tel(ms)
        if armed or n > 100:
            t = t.replace("FAULT,ESTOP_ACTIVE", "ARMED,NONE")
        h.accept(page(k, t, d, start=h.cursor+1, now=ms+5, rx=ms), AT)
    assert not h.errors and ("j3_delta_a" in h.rows[-1]) == estimate
    if estimate:
        assert h.rows[-1]["j3_delta_a"] > 0 and h.rows[-1]["j4_delta_a"] == 0
    h.accept(page(K, tel(), ADC, boot=24), AT)
    assert "j3_delta_a" not in h.rows[-1]


def test_corrupt_proof_never_shows_confirmed():
    h = History()
    h.accept(page(tel(), PROOF.replace(",222,322,", ",222,323,"), tel(200)), AT)
    assert h.errors == 1 and "proof_stage" not in h.rows[-1] and not h.trials


def test_wifi_browser_expires_independent_of_usb(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PC.parent/"03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    h = History()
    h.accept(page(K, GYRO, ADC, tel()), AT)
    mock = """<script>
    window.view = {phase:"WIFI",age:50,rows:%s};
    window.fetch = async path => ({ok:path==="/data",json:async()=>view});
    </script>""" % json.dumps(h.rows)
    with Chrome(tmp_path) as chrome:
        chrome.page(mon.page(columns=COLUMNS).replace("</style>", "</style>"+mock))
        assert chrome.evaluate('online && $("up").textContent==="0.0020"')
        view = chrome.evaluate("""(()=>{
            lastReceived=performance.now()-550; paint();
            return [online,$("up").textContent,$("stop").textContent,$("usb").textContent]
        })()""")
        assert view == [False, "—", "S0 · 미확인", "무선 기록 표본 지연"]


def test_late_attach_is_distinct_from_loss_and_boot_counter(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PC.parent/"03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    h = History()
    def diag(tag, n):
        return seal(f"D183,{tag},1,100,204800,204700,150000,1500,210000,209000,2,1,3,4,{n}")
    h.accept(page(K, GYRO, tel(), diag(55, 246), start=2251, first=2251), AT)
    initial = h.rows[0]
    assert h.segment == 1 and initial["wifi_before_start"] == initial["wifi_missing"] == 2250
    assert initial["wifi_gap"] == initial["diag_increase"] == 0
    h.accept(page(K, GYRO, tel(), diag(55, 249), start=2257, first=2257), AT)
    assert h.rows[1]["wifi_gap"] == 2 and h.rows[1]["diag_increase"] == 3
    h.accept(page(K, GYRO, tel(stm=77), diag(77, 0), boot=100, start=3, first=3), AT)
    assert h.rows[-1]["diag_increase"] == 0 and h.rows[-1]["wifi_gap"] == 4
    with Chrome(tmp_path) as chrome:
        chrome.page(mon.page(h.rows, columns=COLUMNS))
        assert chrome.evaluate('jump(0); $("notice").textContent') == "구동 차단 · ESTOP_ACTIVE"
        assert "2250건" in chrome.evaluate('$("link").textContent')
        msg = chrome.evaluate('jump(1); $("notice").textContent')
        assert "누락 2건" in msg and "생략 증가 3건" in msg


def test_first_empty_page_still_starts_observation():
    h = History()
    h.accept(page(), AT)
    h.accept(page(tel(), start=41, first=41), AT)
    assert h.before_start == 0 and h.rows[-1]["wifi_gap"] == 40


@pytest.mark.parametrize("wire,expected", [
    ("WGIFR9RXF_A2C9RX2qFCi0U0e3w00500503262", dict(
        directions="FR", targets=[500,500], ff_pm=[None,180], i_bounds_pm=[-30,40],
        axis_kp=[80,121], axis_ki=[140,300], launch_pm=[150,150],
        cap_pm=[900,900], boost_ms=250, seconds=0)),
    ("WGIXR000000009RX00CZ800E47qy000800F2DB", dict(
        directions="XR", targets=[0,8000], ff_pm=[None,0], i_bounds_pm=[0,900],
        axis_kp=[0,100], axis_ki=[0,200], launch_pm=[0,150],
        cap_pm=[0,900], boost_ms=500, seconds=60)),
    ("WGIFR9RX2MCZ89RX2MCZ8F_F_3w005005035B2", dict(
        directions="FR", targets=[500,500], ff_pm=[150,150], i_bounds_pm=None,
        axis_kp=[100,100], axis_ki=[200,200], launch_pm=[150,150],
        cap_pm=[900,900], boost_ms=250, seconds=0)),
])
def test_pi_settings_round_trip(tmp_path, wire, expected):
    history = History(tmp_path)
    history.accept(page(PROOF.replace(PLAN + crc(PLAN), wire)), AT)
    assert not history.errors, history.problem
    saved = json.loads((tmp_path / "trial-22-55-70.json").read_text())
    assert saved["esp_result"]["requested"] == dict(mode="I", surface="G", wire=wire, **expected)


@pytest.mark.parametrize("start,replacement", [
    (2, "P"), (3, "X"), (5, "?"), (10, "___"), (21, "F_"), (25, "000"),
    (28, "009"), (31, "801"), (28, "0L0"),
])
def test_bad_pi_settings_are_not_logged(tmp_path, start, replacement):
    original = "WGIFR9RXF_A2C9RX2qFCi0U0e3w0050050"
    body = original[:start] + replacement + original[start+len(replacement):]
    history = History(tmp_path)
    history.accept(page(PROOF.replace(PLAN + crc(PLAN), body + crc(body)), tel()), AT)
    assert history.errors == 1 and not history.trials
    assert not list(tmp_path.glob("trial-*.json"))
    assert history.rows[-1]["ms"] == 100


def test_ws_target_report_is_not_uart_delivery(tmp_path):
    h = History(tmp_path)
    h.accept(page("WSSET,55,70,B,1,7,5,107,4,accepted",
                  "WSSET,55,70,B,1,7,6,109,0,ticket"), AT)
    trial, = h.trials.values()
    accepted, rejected = trial["events"]
    assert accepted["q"] == 5 and accepted["ws_session"] == 7
    assert accepted["ws_rx_ms"] == 107 and accepted["decision_ms"] == 3
    assert accepted["target_seq"] == 4 and rejected["target_seq"] == 0
    assert trial["dv1_ws_set"]["decision"] == "ticket"
    assert "dv1_set" not in trial and "dv1_feedback" not in trial and not h.errors


@pytest.mark.parametrize("bad", ["0,70,B,1,1,2,100,1,accepted",
    "55,70,X,1,1,2,100,1,accepted", "55,70,B,1,1,2,111,1,accepted",
    "55,70,B,1,1,2,100,0,accepted", "55,70,B,1,1,2,100,1,owner",
    "55,70,B,1,1,2,100,0,invented", "55,70,B,1,1,0,100,0,sequence",
    "55,70,B,1,1,2,100,0,format", "55,70,B,1,1,2,100,1,accepted,extra"])
def test_invalid_ws_input_preserves_next_tel(bad):
    h = History()
    h.accept(page("WSSET," + bad, tel()), AT)
    assert h.errors == 1 and not h.trials and len(h.rows) == 1


@pytest.mark.parametrize("left,right", [(2100, -2100), (-6730, 6774), (2147483647, -2147483647)])
def test_ros_ground_result_over_usb_and_wifi(left, right):
    body = ("TRK183,base=70,phase=5,on=20,off=14500,end=14500,reason=dv_end,"
            f"changes=144,l=120,r=-120,src=R,dl={left},dr={right}")
    result = mon.track183((body + "\r\n").encode())
    assert (result["gd_last_l_count"], result["gd_last_r_count"]) == (left, right)
    h = History()
    h.accept(page(seal("R183,55," + body)), AT)
    trial, = h.trials.values()
    assert not h.errors and trial["stm_result"] == result


@pytest.mark.parametrize("suffix", [
    "dl=2100,dr=0", "dl=0,dr=-2100", "src=B,dl=1,dr=1", "src=R,dl=2147483648,dr=0",
    "src=R,dl=0,dr=-2147483648", "src=R,src=R,dl=0,dr=0",
])
def test_only_scoped_ros_ground_counts_are_extended(suffix):
    raw = END.split("55,")[1].split("dl=")[0] + suffix + "\r\n"
    with pytest.raises(ValueError, match="TRK183"):
        mon.track183(raw.encode())
