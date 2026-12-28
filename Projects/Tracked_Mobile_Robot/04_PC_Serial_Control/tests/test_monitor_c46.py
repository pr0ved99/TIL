"""C-46 recording contract on the C-45 board captures and a read-only pipe."""
import csv
import gzip
import json
import math
import os
from pathlib import Path
import sys
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

PC = Path(__file__).resolve().parents[1]
SOURCE = PC.parent / "assets/logs/pcb_design/2026-12-22_first_board/imu_c45"
sys.path.insert(0, str(PC / "tools"))
import monitor_c46 as mon
import monitor_capture as live
from export_sensor_link import measurements

RAW = (SOURCE / "run2/raw.bin").read_bytes().splitlines(keepends=True)
AT = "2026-12-24T12:39:30.230+09:00"


def stream(monitor, lines):
    return [row for line in lines if (row := monitor.usb(AT, line))]


def test_real_usb_equivalence():
    rows, m = mon.replay(SOURCE / "run2", True)
    checked = measurements(RAW)
    assert m.issues == 0 and len(rows) == len(checked) == 434
    for r, old in zip(rows, checked):
        assert (r["ms"], r["seq"]) == (old["board_ms"], old["seq"])
        assert r["j7_v"] == old["j7_uv"]/1e6 and r["j8_v"] == old["j8_uv"]/1e6
        assert r["j3_v"] == float(old["pc0_pin_v"]) and r["j4_v"] == float(old["pc1_pin_v"])
        if old["observed_blocks"] == 10:
            assert r["j5_c"] == pytest.approx(float(old["pc2_bench_c"]), abs=.00006)
            assert r["j6_c"] == pytest.approx(float(old["pc3_bench_c"]), abs=.00006)
        else:
            assert "temp_ms" not in r and "j5_c" not in r and "j6_c" not in r
    assert sum("gyro_ms" in r for r in rows) == 431
    assert rows[3]["x_dps"] == pytest.approx(math.degrees(-.004), abs=1e-5)
    assert sum("tel_ms" in r for r in rows) == 375
    assert all(r["drive"] is False for r in rows if "tel_ms" in r)
    assert rows[-1]["err"] == 14 and "left_pwm_permille" not in rows[-1]
    assert sum("j3_delta_a" in r for r in rows) == 276
    first = next(i for i,r in enumerate(rows) if "zero3_v" in r)
    base = sum(r["j3_v"] for r in rows[first-99:first+1])/100
    assert rows[first]["zero3_v"] == pytest.approx(base)
    assert rows[first]["j3_delta_a"] == pytest.approx((rows[first]["j3_v"] - base)/.044, abs=1e-6)


def test_default_no_zero():
    rows, _ = mon.replay(SOURCE / "run2")
    assert all("zero3_v" not in r and "j4_delta_a" not in r for r in rows)


def test_run_boundary_and_restart():
    rows, m = mon.replay(SOURCE / "run1", True)
    assert m.issues == 0 and len(rows) == 410
    rows = [r for r in rows if r["boot"] == 2]
    assert len(rows) == 365 and rows[0]["seq"] == 1
    assert "gyro_ms" not in rows[0] and "err" not in rows[0]
    assert rows[-1]["pair"] == "RESTART" and rows[-1]["drive"] is None
    assert not any("zero4_v" in r for r in rows)


@pytest.mark.parametrize("replace", [
    (b"K1,seq=2", b"K1,seq=9"), (b"K1,seq=2,ms=558", b"K1,seq=2,ms=557"),
    (b"pc0_x100=205024", b"pc0_x100=0"), (b"pc1_x100=204681", b"pc1_x100=409500"),
    (b"CURRENT_ADC,seq=2", b"CURRENT_ADC,seq=X"), (b"CURRENT_ADC,seq=2", b"ABSENT,seq=2")
])
def test_missing_invalid_or_mismatched_input(replace):
    m = mon.Monitor(True)
    rows = stream(m, [raw.replace(*replace) for raw in RAW[:100]])
    assert m.issues and all(r["seq"] != 2 for r in rows)


def test_invalid_temp_or_gyro_does_not_turn_into_zero():
    m = mon.Monitor()
    rows = stream(m, [raw.replace(b"TEMP_AVG,seq=10,", b"TEMP_AVG,seq=90,")
                      .replace(b"IMU_GYRO,rx_ms=", b"IMU_GYRO,broken=") for raw in RAW[:90]])
    assert m.issues and all("gyro_ms" not in r and "j5_c" not in r for r in rows)


def test_usb_partial_temperature_window():
    start = next(i for i,line in enumerate(RAW) if line.startswith(b"CURRENT_ADC,seq=7,"))
    rows = stream(mon.Monitor(True), RAW[start:start+110])
    assert [r["seq"] for r in rows if "j6_c" in r] == [20]
    assert "tel_ms" not in rows[-1]


@pytest.mark.parametrize("condition", ["stale", "age", "clock", "k1", "unavailable", "output", "relay"])
def test_untrusted_status(condition):
    m = mon.Monitor(True)
    msg = json.loads((SOURCE / "run2/status.jsonl").read_text().splitlines()[0])
    msg["local_time"] = AT
    if condition == "stale":
        msg["stm_stale"] = True
    if condition == "age":
        msg["stm_age_ms"] = 500
    if condition == "clock":
        msg["stm_t_ms"] = 0
    if condition == "k1":
        msg["k1"]["j7_uv"] += 1
    if condition == "unavailable":
        msg["k1"] = None
    if condition == "output":
        msg["left_pwm"] = 1
    if condition == "relay":
        msg["pair41"]["drive"] = True
    m.status(msg)
    rows = stream(m, RAW[:310])
    if condition in ("output","relay"):
        assert any(r.get("tel_ms") for r in rows)
        assert not m.reference
    else:
        assert all("tel_ms" not in r for r in rows)


def test_browser_files_and_no_overwrite(tmp_path):
    rows, audit = mon.replay(SOURCE / "run2", True)
    out = tmp_path/"monitor"
    mon.save(rows, out, audit.gyro_records)
    with out.with_suffix(".csv").open(encoding="utf-8-sig") as f:
        assert len(list(csv.DictReader(f))) == len(rows)
    assert "/*RECORDS*/null" not in out.with_suffix(".html").read_text()
    assert "</script><b>" not in mon.page([{"state":"</script><b>"}])
    with pytest.raises(FileExistsError):
        mon.save(rows, out, audit.gyro_records)


def test_live_reader_does_not_need_write_access(tmp_path):
    def fake_poll(stop, inbox, folder):
        (folder/"status.jsonl").touch()
    a, b = os.pipe()
    def push():
        with os.fdopen(b, "wb") as w:
            for line in RAW:
                w.write(line[:9])
                w.write(line[9:])
    thread = Thread(target=push)
    thread.start()
    view = live.Display()
    try:
        live.capture(a, tmp_path, mon.Monitor(), view, 5, fake_poll)
    finally:
        os.close(a)
        thread.join(1)
    assert (tmp_path/"raw.bin").read_bytes() == b"".join(RAW)
    with gzip.open(tmp_path/"reads.time.gz", "rt") as f:
        assert sum(int(line.split()[1]) for line in f) == len(b"".join(RAW))
    rows, m = mon.replay(tmp_path)
    assert rows == view.rows and len(rows) == 434 and not m.issues and view.phase == "END"


def test_only_local_read_routes():
    view = live.Display()
    with live.ThreadingHTTPServer(("127.0.0.1", 0), view.handler(mon.page())) as server:
        t = Thread(target=server.serve_forever, daemon=True)
        t.start()
        url = f"http://127.0.0.1:{server.server_port}"
        try:
            assert json.load(urlopen(url+"/data"))["phase"] == "WAIT"
            assert b"const records=null" in urlopen(url).read()
            with pytest.raises(HTTPError) as ex:
                urlopen(url+"/api/status")
            assert ex.value.code == 404
            with pytest.raises(HTTPError) as ex:
                urlopen(url+"/data", data=b"")
            assert ex.value.code == 501
        finally:
            server.shutdown()
            t.join(1)


def test_c46_gyro_arriving_before_earlier_adc(tmp_path):
    rows, m = mon.replay(SOURCE.parent / "monitor_c46", True)
    assert not m.issues and len(rows) == 1708 and len(m.gyro_records) == 1704
    assert len({r[2] for r in m.gyro_records}) == 1704
    assert all("gyro_ms" not in r for r in rows[:3])
    assert all(0 <= r["gyro_age_ms"] == r["ms"]-r["gyro_ms"] <= 100 for r in rows[3:])
    assert len({r["gyro_ms"] for r in rows[3:]}) == 1703
    assert len({r["last_seq"] for r in rows if "last_seq" in r}) == 3
    mon.save(rows, tmp_path/"monitor", m.gyro_records)
    with (tmp_path/"monitor_gyro.csv").open(encoding="utf-8-sig") as f:
        original = list(csv.DictReader(f))
    assert len(original) == 1704 and any(r["rx_ms"] == "96659" for r in original)


def test_gyro_future_only_stale_reset_and_uint32_wrap():
    m = mon.Monitor()
    link = b"SENSOR_LINK,poll_max_ms=1,enc_max_ms=5,gyro_n=1,imu=OK,usb_err=0\r\n"
    a = RAW[8].replace(b"ms=458", b"ms=10")
    k = RAW[9].replace(b"ms=458", b"ms=10")
    assert a.startswith(b"CURRENT_ADC,") and k.startswith(b"K1,")
    def gyro(ms, seq):
        return f"IMU_GYRO,rx_ms={ms},seq={seq},x_mrad_s=1,y_mrad_s=1,z_mrad_s=1\r\n".encode()
    r = stream(m, [link, gyro(2**32-85, 255), gyro(15, 0), a, k])[0]
    assert r["gyro_age_ms"] == 95 and r["gyro_seq"] == 255
    m.reset()
    assert "gyro_seq" not in stream(m, [link, gyro(15, 0), a, k])[0]
    m.reset()
    assert "gyro_seq" not in stream(m, [link, gyro(2**32-290, 99), a, k])[0]


def test_air48_signal_is_not_permission_or_automatic_zero():
    m = mon.Monitor(True)
    msg = json.loads((SOURCE / "run2/status.jsonl").read_text().splitlines()[0])
    msg["local_time"] = AT
    msg["pair41"].update(mode="AIR048", drive=True)
    m.status(msg)
    m.usb(AT, b"AIR48,base=72,tag=MXULF090050143,phase=5,on=2,off=3,end=4,reason=reverse\r\n")
    rows = stream(m, RAW[:310])
    assert any(r.get("mode") == "AIR048" for r in rows)
    assert rows[-1]["air_reason"] == "reverse"
    assert "air_sync" not in rows[-1]
    assert not m.reference
    msg["pair41"]["drive"] = False
    m.status(msg)
    assert m.web is None
    m.reset()
    assert not m.air_end


@pytest.mark.parametrize("mode", ["AIR048", "GND179", "GND180"])
def test_c52_separate_pair_and_stm_latch(tmp_path, monkeypatch, mode):
    monkeypatch.syspath_prepend(str(PC.parent / "03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome

    def row(pair, state, reason, age=40):
        return dict(boot=1, ms=100, pc_time=AT, mode=mode, pair=pair,
                    state=state, reason=reason, tel_ms=100, tel_age_ms=age,
                    left_pwm_permille=0, right_pwm_permille=0)

    samples = [row("MATCH", "FAULT", "ESTOP_ACTIVE"),
               row("MATCH", "FAULT", "ESTOP_LATCHED"),
               row("RESTART", "DISARMED", "BOOT"),
               row("RESTART", "FAULT", "ESTOP_ACTIVE"),
               row("MATCH", "DISARMED", "BOOT"),
               row("MATCH", "DISARMED", "BOOT", 500)]
    with Chrome(tmp_path) as chrome:
        chrome.page(mon.page(samples))
        views = chrome.evaluate("""data.map((_,n)=>{
            jump(n);
            return [$("pair").textContent,$("stop").textContent,$("notice").textContent];
        })""")
    for n in range(5):
        assert samples[n]["pair"] in views[n][0]
        assert ("DISARMED" if n in (2, 4) else samples[n]["reason"]) in views[n][1]
        assert ("구동 차단" in views[n][2]) == (n < 4)
    assert "MATCH" not in views[5][0] and "미확인" in views[5][1]
    assert "구동 허용" not in str(views)


C55_EVENT = b"AIR48,base=72,tag=MXULF090050143,phase=2,on=0,off=0,end=4,reason=dma_pending"


@pytest.mark.parametrize("suffix", [
    b",pub=12,dma=12", b",pub=0,dma=1,ndtr=1400,sync=4294967296",
    b",pub=-1,dma=1,ndtr=0,sync=0", b",dma=2,pub=3,ndtr=100,sync=1",
])
def test_c55_bad_event(suffix):
    m = mon.Monitor()
    m.usb(AT, C55_EVENT + suffix + b"\r\n")
    assert m.air_end is None and m.issues == 1


def test_c55_adc_snapshot(tmp_path, monkeypatch):
    m = mon.Monitor()
    m.usb(AT, C55_EVENT + b",pub=3,dma=3,ndtr=2800,sync=0\r\n")
    row = stream(m, RAW[:310])[-1]
    assert row["air_reason"] == "dma_pending"
    fields = ("air_pub", "air_dma", "air_ndtr", "air_sync")
    assert [row[key] for key in fields] == [3, 3, 2800, 0]
    assert set(fields) <= set(mon.COLUMNS)
    monkeypatch.syspath_prepend(str(PC.parent / "03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    with Chrome(tmp_path) as chrome:
        chrome.page(mon.page([row]))
        assert "dma_pending" in chrome.evaluate('$("drive").textContent')
        assert "ADC 반영 3 · DMA 완료 3 · NDTR 2800 · 갱신 확인 0회" in chrome.evaluate('$("link").textContent')
    m.reset()
    assert not m.air_end


C62 = (b"AIR48,base=72,tag=MXURF090050167,phase=6,on=10,off=5010,end=5073,reason=reverse,"
       b"pub=50,dma=50,ndtr=2800,sync=33,valid=1,sample=5073,prev=2218,count=2217,"
       b"cps=480,back=53,bprev=2219,bcps=480\r\n")


@pytest.mark.parametrize("was,bad", [
    (b",valid=1", b""), (b",bcps=480", b""), (b"phase=6", b"phase=5"),
    (b"back=53", b"back=0"), (b"back=53", b"back=64"), (b"back=53", b"back=101"),
    (b"sample=5073", b"sample=4294967296"), (b"prev=2218", b"prev=9223372036854775808"),
    (b"count=2217", b"count=-9223372036854775809"), (b"cps=480,", b"cps=-2147483649,"),
    (b"bprev=2219", b"bprev=-9223372036854775808"), (b"bcps=480", b"bcps=-1"),
])
def test_c62_reject_corrupt(was, bad):
    m = mon.Monitor()
    m.usb(AT, C62.replace(was, bad))
    assert m.air_end is None and m.issues == 1


def test_c62_terminal_and_coast_are_distinct(tmp_path, monkeypatch):
    m = mon.Monitor()
    m.usb(AT, C62)
    assert m.issues == 0
    row = stream(m, RAW[:510])[-1]
    assert row["air_back"] == 53 and row["air_bprev"] == "2219" and row["air_bcps"] == 480
    assert row["air_sample"] == 5073 and row["air_delta"] == "-1" and row["air_cps"] == 480
    assert set(m.air_end) <= set(mon.COLUMNS)
    monkeypatch.syspath_prepend(str(PC.parent / "03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    with Chrome(tmp_path) as chrome:
        chrome.page(mon.page([row]))
        state = chrome.evaluate('$("link").textContent')
        assert "2218 → 2217 (Δ -1)" in state and "+53ms · 2219" in state
    m.reset()
    assert m.air_end is None


def test_c62_full_width_and_invalid_encoder():
    for valid in (0, 1):
        m = mon.Monitor()
        msg = C62.replace(b"valid=1", f"valid={valid}".encode())
        msg = msg.replace(b"2218", b"9223372036854775807").replace(b"2217", b"-9223372036854775808")
        m.usb(AT, msg)
        assert m.issues == 0 and m.air_end["air_prev"] == "9223372036854775807"
        assert m.air_end.get("air_delta") == ("-18446744073709551615" if valid else None)


GD179 = (b"GND179,base=72,phase=7,on=10,off=5010,end=5620,reason=done,"
         b"updates=47,first=340,l=64,r=99,dl=2010,dr=2000\r\n")


def test_gnd179_end_and_mode():
    m = mon.Monitor(True)
    msg = json.loads((SOURCE / "run2/status.jsonl").read_text().splitlines()[0])
    msg["local_time"] = AT
    msg["pair41"].update(mode="GND179", drive=True)
    m.status(msg)
    m.usb(AT, GD179)
    rows = stream(m, RAW[:1500])
    assert m.issues == 0 and any(r.get("mode") == "GND179" for r in rows)
    assert not m.reference and not m.air_end
    assert rows[-1]["gd_first_l_pm"] == 64 and rows[-1]["gd_first_r_pm"] == 99
    assert rows[-1]["gd_reason"] == "done" and set(m.ground_end) <= set(mon.COLUMNS)
    assert all("gd_end" not in r for r in rows if r["ms"] < 5620)
    msg["pair41"]["drive"] = False
    m.status(msg)
    assert m.web is None
    m.reset()
    assert not m.ground_end
    m.usb(AT, b"GND179,base=72,phase=5,on=5,off=505,end=505,reason=no_start,"
              b"updates=0,first=0,l=0,r=0,dl=5,dr=6\r\n")
    assert m.ground_end["gd_reason"] == "no_start" and m.issues == 0


@pytest.mark.parametrize("bad", [b"phase=6", b"first=500", b"updates=0", b"l=101",
                                 b"dr=2100", b"off=110", b"base=4294967296"])
def test_gnd179_invalid(bad):
    m = mon.Monitor()
    field = bad.split(b"=")[0]
    row = b",".join(bad if t.startswith(field + b"=") else t for t in GD179[:-2].split(b","))
    m.usb(AT, row+b"\r\n")
    assert m.issues == 1 and m.ground_end is None


@pytest.mark.parametrize("change", [
    (b"steps=1", b"steps=4"), (b"l=1,", b"l=0,"),
    (b"60:24:24", b"60:24:9"), (b"60:24:24", b"60:24:60"),
    (b"off=79", b"off=10"), (b"60:", b"59:"), (b"dl=48", b"dl=10"),
])
def test_gnd180_reader_rejects(change):
    row=(b"GND180,base=72,phase=7,on=4294967255,off=79,end=580,reason=done,"
         b"steps=1,l=1,r=1,dl=48,dr=48,windows=60:24:24/60:24:24\r\n")
    good, bad = mon.Monitor(), mon.Monitor()
    good.usb("test", row)
    assert good.ground_end["gd_outcome"] == "found"
    bad.usb("test", row.replace(*change, 1))
    assert bad.issues == 1 and not bad.ground_end


def test_gnd180_end_and_mode():
    m = mon.Monitor(True)
    msg = json.loads((SOURCE / "run2/status.jsonl").read_text().splitlines()[0])
    msg["local_time"] = AT
    msg["pair41"].update(mode="GND180", drive=True)
    m.status(msg)
    raw = (b"GND180,base=72,phase=7,on=10,off=370,end=970,reason=done,"
           b"steps=3,l=1,r=3,dl=72,dr=24,windows=60:12:0/60:12:0/60:12:0/"
           b"60:12:0/60:12:12/60:12:12\r\n")
    m.usb(AT, raw)
    rows = stream(m, RAW[:1500])
    assert m.issues == 0 and any(r.get("mode") == "GND180" for r in rows)
    assert not m.reference and set(m.ground_end) <= set(mon.COLUMNS)
    assert rows[-1]["gd_hit_l_pm"] == 120 and rows[-1]["gd_hit_r_pm"] == 140
    assert all("gd_end" not in r for r in rows if r["ms"] < 970)
    msg["pair41"]["drive"] = False
    m.status(msg)
    assert m.web is None
    m.usb(AT, raw)
    assert m.issues == 1
    m.reset()
    assert not m.ground_end


@pytest.mark.parametrize("right,outcome", [(0, "limit"), (9, "found")])
def test_gnd180_nine_steps(right, outcome):
    halves = ["25:5:0"] * 16 + (["25:5:5"] if right else ["25:5:0"]) * 2
    raw = ("GND180,base=72,phase=7,on=10,off=460,end=970,reason=done,"
           f"step_ms=50,steps=9,l=1,r={right},dl=90,dr={10 if right else 0},"
           "windows=" + "/".join(halves) + "\r\n").encode()
    m = mon.Monitor()
    m.usb(AT, raw)
    assert m.ground_end["gd_outcome"] == outcome
    assert m.ground_end["gd_hit_r_pm"] == (200 if right else 0)
    assert m.ground_end["gd_step_ms"] == 50
    m.reset()
    m.usb(AT, raw.replace(b"step_ms=50,", b""))
    assert not m.ground_end


@pytest.mark.parametrize("coast", [0, 2])
def test_gnd180_cut_only_after_first_hit(coast):
    raw = (f"GND180,base=72,phase=7,on=10,off=110,end=610,reason=done,"
           f"step_ms=50,cut=1,steps=2,l=1,r=2,dl={10+coast},dr=10,"
           f"windows=25:5:0/25:5:0/25:{coast}:5/25:0:5\r\n").encode()
    result = mon.ramp180(raw)
    assert result["gd_cut_on_hit"] and result["gd_outcome"] == "found"
    assert (result["gd_hit_l_pm"], result["gd_hit_r_pm"]) == (120, 130)
    # Older trials hold the first duty. A stopped track must still fail.
    for bad in (raw.replace(b"cut=1,", b""), raw.replace(b"cut=1", b"cut=2"),
                raw.replace(b"25:5:0", b"25:4:0", 1)):
        with pytest.raises(ValueError):
            mon.ramp180(bad)


def test_m50_signed_counts_and_delay():
    # The right track rolls back at 12%, then starts at 13%. The last
    # position is a net displacement, not the sum of positive increments.
    raw = (b"GND180,base=72,phase=7,on=10,off=116,end=616,reason=done,"
           b"step_ms=50,cut=1,m50=1,wait=6,steps=2,l=1,r=2,dl=-2,dr=0,"
           b"windows=25:5:-5/25:5:-5/25:-6:5/25:-6:5\r\n")
    result = mon.ramp180(raw)
    assert result["gd_max_wait_ms"] == 6 and result["gd_last_l_count"] == -2
    assert result["gd_outcome"] == "found" and result["gd_hit_r_pm"] == 130
    for bad in (raw.replace(b"m50=1,wait=6,", b""), raw.replace(b"r=2,", b"r=1,"),
                raw.replace(b"wait=6", b"wait=7"), raw.replace(b":-6:", b":-25:"),
                raw.replace(b"dr=0", b"dr=98")):
        with pytest.raises(ValueError):
            mon.ramp180(bad)
