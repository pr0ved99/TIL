"""C-76 PC contract. Synthetic diagnostics only, no serial devices or network."""
from binascii import crc_hqx
import csv
import json
import os
from pathlib import Path
import sys
import threading
import pytest

PC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PC / "tools"))
import adc_quality as quality
import monitor_c46 as mon
import monitor_capture as capture

BASE = PC.parent / "assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/before"
AT = "2026-12-28T01:29:13.093+09:00"
GOLD = (b"ADCQ1,00000001,000001CA,0,C8,578,571,00000000,0020020000,5DE5DE0000,"
        b"0020020000,000FFF0101,8008000000,8028020000,8028020000*1399\r\n")


def frame(body):
    return body + f"*{crc_hqx(body, 65535):04X}\r\n".encode()


def packet(seq=1, ms=None, dropped=0, j3=b"8008000000"):
    half = (seq - 1) % 2
    ms = (358 + seq * 100) % 2**32 if ms is None else ms
    ndtr = 1400 * (half + 1)
    head = f"ADCQ1,{seq:08X},{ms:08X},{half},C8,{ndtr:03X},{ndtr-7:03X},{dropped:08X},"
    return frame(head.encode()+b"0020020000,5DE5DE0000,0020020000,"+j3+b",8008000000,8028020000,8028020000")


def fault(reason=b"adc_or_dma_error", flags=3):
    return frame(b"ADCF1,00000002,0000022E,1,00000001," + reason +
                 f",AF0,00000002,00000001,{flags:02X},00000000".encode())


def test_known_wire_order_and_extremes():
    assert GOLD == packet(j3=b"000FFF0101") and len(GOLD) == 129
    d = quality.decode(GOLD)
    assert [d[pin+"_min"] for pin in quality.PINS] == [2, 1502, 2, 0, 2048, 2050, 2050]
    assert (d["j3_max"], d["j3_low"], d["j3_high"]) == (4095, 1, 1)
    assert d["scans"] == 200 and d["seq"] == 1 and d["ms"] == 458
    assert quality.decode(packet(2, j3=b"000000C800"))["j3_low"] == 200
    assert quality.decode(packet(3, j3=b"FFFFFF00C8"))["j3_high"] == 200


@pytest.mark.parametrize("group", [b"FFF0000101", b"000FFFC801", b"000FFF0000", b"0000000100",
                                   b"FFFFFF0001", b"8008010100", b"8008010001", b"+008010000",
                                   b"80080f0000", b"800801000", b"80080100000"])
def test_reject_impossible_channel_even_with_correct_crc(group):
    with pytest.raises(ValueError):
        quality.decode(packet(j3=group))


@pytest.mark.parametrize("old,new", [(b",0,C8",b",1,C8"), (b",C8,",b",C7,"), (b"578", b"579"),
                                    (b"571", b"000"), (b"578",b"570"), (b",0,C8", b",0,0C8"),
                                    (b"000001CA",b"00001CA"), (b"8008000000,", b"")])
def test_reject_invalid_block(old,new):
    with pytest.raises(ValueError):
        quality.decode(frame(GOLD.split(b"*")[0].replace(old,new)))


@pytest.mark.parametrize("raw", [GOLD[:-1],GOLD[:-2]+b"\n",GOLD+GOLD,GOLD[:40]+b"\xff"+GOLD[41:],
                                GOLD.replace(b"000FFF0101", b"000FFF0102"),fault(b"new_reason"),fault(flags=8)])
def test_bad_line_never_reuses_values_or_advances_sequence(raw):
    m = mon.Monitor(adc=quality.Reader())
    for line in [packet(),raw,packet(3)]:
        m.usb(AT,line)
    first,bad,last = m.adc.events
    assert bad["kind"] == "invalid" and "seq" not in bad and "j3_min" not in bad
    assert last["missing"] == last["unknown"] == 1 and not last["skipped"] and not m.issues


@pytest.mark.parametrize("reason", quality.REASONS)
def test_fault_independent_of_k1(reason):
    d = quality.decode(fault(reason))
    assert d["reason"] == reason.decode() and d["ovr"] == d["dma_off"] == 1
    assert d["dma_error"] == 1 and "j3_high" not in d
    unknown = quality.decode(frame(fault(reason,4).split(b"*")[0].replace(b",1,",b",F,").replace(b",AF0,",b",FFF,")))
    assert all(unknown[k] is None for k in ("half","ndtr","ovr","dma_off"))


def test_wrap_gaps_order_drop_and_restart():
    m = mon.Monitor(adc=quality.Reader())
    for row in [packet(0xffffffff,2**32-80,0xffffffff),packet(0,20,0xffffffff),packet(3,321,0),
                packet(3,321),packet(4,421,2),packet(4,421),fault(),packet(5,521)]:
        m.usb(AT,row)
    _,wrap,gap,duplicate,bad,normal,stop,late = m.adc.events
    assert wrap["timing"] == "ok" and wrap["missing"] == 0
    assert gap["timing"] == "check" and (gap["missing"],gap["skipped"],gap["unknown"]) == (2,1,1)
    assert duplicate["reason"] == "order" and bad["reason"] == "drop_count"
    assert normal["missing"] == 0 and stop["kind"] == "fault" and late["reason"] == "after_fault"
    m.reset()
    m.usb(AT,GOLD)
    assert m.adc.events[-1]["boot"] == 2 and "missing" not in m.adc.events[-1]


def test_exact_pair_by_boot_sequence_and_time():
    for s,ms,expected in [(468,47158,1),(469,47158,0),(468,47159,0)]:
        m = mon.Monitor(adc=quality.Reader())
        for line in (BASE/"raw.bin").read_bytes().splitlines(True)[:4]:
            m.usb(AT,line)
        m.usb(AT,packet(s,ms))
        assert m.adc.events[-1]["paired"] == expected
        m.usb(AT,b"ENC_SELF_TEST,restart\r\n")
        m.usb(AT,packet(s,ms))
        assert m.adc.events[-1]["paired"] == 0 and "missing" not in m.adc.events[-1]


def test_legacy_capture_unchanged_and_no_fake_diagnosis(tmp_path):
    adc = quality.Reader()
    rows, m = mon.replay(BASE, adc=adc)
    assert len(rows) == 300 and not adc.events
    assert (m.issues,m.problem) == (1,"trailing partial USB record")
    mon.save(rows,tmp_path/"monitor",m.gyro_records,adc)
    assert not (tmp_path/"monitor_adc.csv").exists()


def test_live_split_read_and_fault_only_replay(tmp_path):
    def no_wifi(stop, inbox, folder):
        (folder/"status.jsonl").touch()
    a,b = os.pipe()
    def send():
        with os.fdopen(b,"wb",buffering=0) as w:
            for part in (fault()[:10],fault()[10:],GOLD[:33]):
                w.write(part)
    sender = threading.Thread(target=send)
    sender.start()
    try:
        live = capture.Display()
        capture.capture(a,tmp_path,mon.Monitor(adc=quality.Reader()),live,2,no_wifi)
    finally:
        os.close(a)
        sender.join(1)
    adc = quality.Reader()
    rows,_ = mon.replay(tmp_path,adc=adc)
    assert rows == []
    assert [e["kind"] for e in adc.events] == [e["kind"] for e in live.adc] == ["fault","invalid"]
    mon.save(rows,tmp_path/"monitor",[],adc)
    with (tmp_path/"monitor_adc.csv").open(encoding="utf-8-sig") as f:
        saved = list(csv.DictReader(f))
    assert saved[0]["ovr"] == "1" and saved[1]["reason"] == "framing"
    assert not saved[0]["j3_max"] and not saved[1]["adc_error"]
    with pytest.raises(FileExistsError):
        adc.save(tmp_path/"monitor")


def test_adc_view_does_not_hold_stale_data(tmp_path,monkeypatch):
    monkeypatch.syspath_prepend(str(PC.parent / "03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    m = mon.Monitor(adc=quality.Reader())
    rows=[]
    for line in (BASE/"raw.bin").read_bytes().splitlines(True):
        if row := m.usb(AT,line):
            rows.append(row)
            if len(rows)==1:
                m.usb(AT,packet(row["seq"],row["ms"],j3=b"000FFF0101"))
            else:
                break
    with Chrome(tmp_path) as browser:
        browser.page(mon.page(rows,m.adc))
        assert browser.evaluate('$("adcCoverage").textContent.includes("대응 진단 없음 1건")')
        assert browser.evaluate('jump(0); $("adcBody").rows[0].textContent.includes("4095")')
        assert browser.evaluate('jump(1); $("adcTable").hidden && !$("adcBody").rows.length')
        fake='window.fetch=async()=>({ok:true,json:async()=>('+json.dumps(
            dict(rows=rows,age=0,phase="USB",adc=m.adc.events))+')});'
        browser.page(mon.page().replace("<script>", "<script>"+fake))
        assert browser.evaluate('!$("adcTable").hidden && $("adcBody").rows.length===7')
        assert browser.evaluate('online=false;paint();$("adcTable").hidden')
        bad = quality.Reader()
        bad.feed(AT, fault(), 1, [])
        browser.page(mon.page([],bad))
        assert browser.evaluate('$("adcTable").hidden && $("adcState").textContent.includes("adc_or_dma_error")')
        assert browser.evaluate('$("count").textContent.includes("0 / 0")')
