"""PC only. Inject missing, frozen and invalid samples into the real monitor."""
from binascii import crc_hqx
import csv
import json
from pathlib import Path
import sys

import pytest

PC = Path(__file__).resolve().parents[1]
SOURCE = PC.parent / "assets/logs/pcb_design/2026-12-22_first_board/air_right_c68/usb/raw.bin"
sys.path.insert(0, str(PC / "tools"))
import monitor_c46 as mon
import monitor_capture as live

AT = "2026-12-28T00:00:00.000+09:00"
FIRST = [line for line in SOURCE.read_bytes().splitlines(True)
         if line.startswith((b"CURRENT_ADC,seq=1,", b"K1,seq=1,"))][:2]
RESET = b"ENC_SELF_TEST,restart\r\n"


def pair(seq, ms):
    return [line.replace(b"seq=1,ms=458,", f"seq={seq},ms={ms},".encode()) for line in FIRST]


@pytest.mark.parametrize("seq,ms", [(1, 458), (1, 558), (2, 458), (0, 358),
                                    (0, 558), (2, 358), (1 + 2**31, 558)])
def test_frozen_or_reversed_sample_does_not_refresh_or_reboot(tmp_path, seq, ms):
    m = mon.Monitor()
    rows = []
    for n, group in enumerate((FIRST, pair(seq, ms), pair(seq, ms), pair(2, 558))):
        for raw in group:
            if row := m.usb(AT.replace("00.000", f"0{n}.000"), raw):
                rows.append(row)
    assert [(r["boot"], r["seq"]) for r in rows] == [(1, 1), (1, 2)]
    assert m.issues == 2
    mon.save(rows, tmp_path / "monitor", [])
    with (tmp_path / "monitor.csv").open(encoding="utf-8-sig") as saved:
        assert [r["seq"] for r in csv.DictReader(saved)] == ["1", "2"]


def test_wrap_gap_restart_and_recovery():
    m = mon.Monitor()
    raw = pair(2**32-1, 2**32-100) + pair(0, 0) + pair(2, 200) + [RESET] + FIRST
    rows = [row for line in raw if (row := m.usb(AT, line))]
    assert [(r["boot"], r["seq"]) for r in rows] == [(1, 2**32-1), (1, 0), (1, 2), (2, 1)]
    assert m.issues == 1 and m.problem == "ADC continuity"


def feed(view, m, lines, received):
    for line in lines:
        view.accept(m, AT, line, received)


@pytest.mark.parametrize("delta", [499, 500, 501])
def test_mcu_time_is_separate_from_pc_arrival(monkeypatch, delta):
    m, view = mon.Monitor(adc=mon.Reader()), live.Display()
    monkeypatch.setattr(live.time, "monotonic", lambda: 20.0)
    start = 2**32 - 200
    feed(view, m, pair(1, start), 19.9)
    # K1 keeps arriving but current is missing, across a board clock wrap.
    feed(view, m, pair(2, delta - 200)[1:], 19.95)
    snap = view.snapshot()
    assert snap["current_age"] == delta and snap["age"] == pytest.approx(100)
    assert snap["blocked"] == "invalid" and len(snap["rows"]) == 1
    feed(view, m, pair(3, delta - 100), 20.)
    assert view.snapshot()["current_age"] == 0 and not view.snapshot()["blocked"]


def test_late_pair_behind_k1_cannot_clear_stale():
    m, view = mon.Monitor(), live.Display()
    feed(view, m, FIRST, 10.)
    feed(view, m, pair(6, 958)[1:], 10.1)
    for seq in (2, 6):
        feed(view, m, pair(seq, 358 + seq * 100), 10.2)
        assert view.blocked == "invalid" and view.current_age == 500
        assert len(view.rows) == 1
    feed(view, m, pair(7, 1058), 10.3)
    assert not view.blocked and view.current_age == 0 and len(view.rows) == 2


def test_invalid_group_delayed_k1_fault_latch_and_new_boot(monkeypatch):
    m, view = mon.Monitor(adc=mon.Reader()), live.Display()
    monkeypatch.setattr(live.time, "monotonic", lambda: 20.)
    feed(view, m, FIRST[:1], 19.4)
    feed(view, m, FIRST[1:], 20.)
    assert view.snapshot()["age"] == pytest.approx(600)
    feed(view, m, [line.replace(b"pc0_x100=204973", b"pc0_x100=0") for line in pair(2, 558)], 20.)
    assert view.snapshot()["blocked"] == "invalid"
    feed(view, m, pair(3, 658), 20.)
    assert not view.snapshot()["blocked"]
    body = b"ADCF1,00000004,000002F6,1,00000003,adc_or_dma_error,AF0,00000002,00000001,03,00000000"
    fault = body + f"*{crc_hqx(body, 65535):04X}\r\n".encode()
    feed(view, m, [fault.replace(b"AF0", b"AF1")], 20.)
    assert not view.snapshot()["blocked"]
    feed(view, m, [fault], 20.)
    assert view.snapshot()["blocked"] == "fault"
    assert view.snapshot()["adc"][-1]["kind"] == "fault"
    feed(view, m, pair(4, 758), 20.)
    assert view.snapshot()["blocked"] == "fault" and len(view.rows) == 2
    feed(view, m, [RESET], 20.)
    snap = view.snapshot()
    assert snap["blocked"] == "restart" and snap["age"] is None and snap["current_age"] is None
    assert not snap["adc"] and m.adc.events[-1]["kind"] == "fault"
    feed(view, m, FIRST, 20.)
    assert not view.snapshot()["blocked"] and view.rows[-1]["boot"] == 2


def test_fault_before_first_group_is_cleared_on_restart():
    m, view = mon.Monitor(adc=mon.Reader()), live.Display()
    body = b"ADCF1,00000000,00000008,F,00000000,adc_dma_start,FFF,00000000,00000000,04,00000000"
    feed(view, m, [body + f"*{crc_hqx(body, 65535):04X}\r\n".encode()], 10.)
    assert view.snapshot()["blocked"] == "fault"
    feed(view, m, [RESET, *FIRST], 11.)
    snap = view.snapshot()
    assert not snap["blocked"] and not snap["adc"] and snap["rows"][-1]["boot"] == 2


@pytest.fixture
def chrome(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PC.parent / "03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    with Chrome(tmp_path) as browser:
        yield browser


def test_temperature_loss_one_channel_wrap_and_recovery(chrome):
    start = 2**32 - 500
    rows = []
    for dt in (0, 999, 1000, 2000, 2999, 3000, 3001, 4000):
        row = dict(boot=1, pc_time=AT, ms=(start + dt) % 2**32)
        if dt % 1000 == 0:
            mon.add_temperatures(row, (210000 if dt in (0, 4000) else 409500, 215000))
        rows.append(row)
    rows.extend([dict(boot=1, pc_time=AT, ms=6500), dict(boot=2, pc_time=AT, ms=100)])
    chrome.page(mon.page(rows))
    cells = chrome.evaluate("""data.map((_,n)=>{
      jump(n);return [...$("motors").rows[5].cells].slice(1).map(c=>c.textContent)
    })""")
    assert cells[0] == cells[1] == cells[7]
    assert all(c == ["ADC 한계", cells[0][1]] for c in cells[2:5])
    assert all(c == ["ADC 한계 · STALE", cells[0][1]] for c in cells[5:7])
    assert cells[8] == ["갱신 지연 · STALE"] * 2
    assert cells[9] == ["수신 대기"] * 2


def test_live_delays_restart_and_recovery(chrome):
    row = dict(boot=1, seq=1, ms=100, j3_v=1.65, j4_v=1.64, pc_time=AT,
               tel_ms=0, tel_age_ms=100, pair="MATCH", imu="OK", gyro_seq=1,
               gyro_age_ms=0, x_dps=0.01)
    fake = """
    window.clock=0;window.lag=0;
    Object.defineProperty(performance,"now",{value:()=>clock});
    window.setTimeout=fn=>{window.tick=fn};
    window.setInterval=fn=>{window.watch=fn};
    window.view={phase:"USB",age:0,rows:[""" + json.dumps(row) + """]};
    window.fetch=async()=>({ok:true,json:async()=>{clock+=lag;return view}});
    """
    chrome.page(mon.page().replace("<script>", "<script>" + fake))
    states = chrome.evaluate("""(async()=>{
      const result=[],check=()=>result.push([$("seq").textContent,
        $("motors").rows[3].cells[1].textContent,$("usb").textContent,
        $("x").textContent,$("pair").textContent]);
      for(const t of [299,300,399,400,499,500]){clock=t;watch();check()}
      const deadlines=result.splice(0,4);
      view.age=400;lag=101;await tick();check();lag=0;
      view.age=10;view.blocked="invalid";
      for(const t of [499,500,501]){view.current_age=t;await tick();check()}
      for(const flag of ["fault","restart",""]){
        view.blocked=flag;view.current_age=0;await tick();check()
      }
      const fetchOK=window.fetch;window.fetch=async()=>{throw Error()};
      await tick();check();window.fetch=fetchOK;await tick();check();
      view.phase="END";await tick();check();
      return [deadlines,result]
    })()""")
    deadlines, states = states
    assert [s[3] for s in deadlines] == ["0.010", "—", "—", "—"]
    assert ["MATCH" in s[4] for s in deadlines] == [True, True, True, False]
    assert all(states[i][:2] == ["1", "1.65000"] for i in (0, 8, 10))
    assert all(states[i][:2] == ["—", "—"] for i in (1, 2, 3, 4, 5, 6, 7, 9, 11))
    labels = [s[2] for s in states]
    assert "STALE" not in labels[3] and all("STALE" in s for s in labels[4:6])
    assert "수집 중단" in labels[6] and "재기동" in labels[7]
    assert "끊김" in labels[9] and "종료" in labels[11]


def test_old_temperature_stays_hidden_when_current_resumes(chrome, monkeypatch):
    m, view = mon.Monitor(), live.Display()
    view.phase = "USB"
    start = SOURCE.read_bytes().split(b"CURRENT_ADC,seq=11,", 1)[0].splitlines(True)
    feed(view, m, start, 10.)
    feed(view, m, pair(11, 1458), 12.)
    with monkeypatch.context() as patch:
        patch.setattr(live.time, "monotonic", lambda: 12.)
        snap = view.snapshot()
    assert snap["age"] == 0 and snap["temp_age"] == 2000
    fake = 'window.fetch=async()=>({ok:true,json:async()=>(' + json.dumps(snap) + ')});'
    chrome.page(mon.page().replace("<script>", "<script>" + fake))
    assert chrome.evaluate('[$("seq").textContent,$("motors").rows[5].cells[1].textContent]') == [
        "11", "갱신 지연"]


def test_offline_example_chapter_buttons(chrome):
    chrome.page((SOURCE.parents[2] / "monitor_c84/simulation.html").read_text())
    cells = chrome.evaluate("""[...document.querySelectorAll("main>article button")].map(b=>{
      b.click();return [$("seq").textContent,...[...$("motors").rows[5].cells].slice(1).map(c=>c.textContent)]
    })""")
    assert cells == [
        ["10", "24.60", "24.14"], ["20", "환산 범위 밖", "24.16"],
        ["40", "환산 범위 밖 · STALE", "24.17"], ["50", "24.63", "24.17"],
        ["60", "갱신 지연", "갱신 지연"], ["80", "갱신 지연 · STALE", "갱신 지연 · STALE"],
        ["90", "24.64", "24.18"],
    ]
