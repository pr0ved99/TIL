"""C-73 offline checks for the live USB parser, replay, display and both CSV writers."""
import csv
from io import StringIO
import json
from pathlib import Path
import re
import sys

import pytest

PC = Path(__file__).resolve().parents[1]
SOURCE = PC.parent / "assets/logs/pcb_design/2026-12-22_first_board"
sys.path.insert(0, str(PC / "tools"))
import monitor_c46 as mon

# The open-like code at C-34 startup inserted in one complete C-68 average.
RAW = (SOURCE / "air_right_c68/usb/raw.bin").read_bytes().split(b"CURRENT_ADC,seq=31,", 1)[0]
FRAME = next(line for line in RAW.splitlines(True) if line.startswith(b"TEMP_AVG,seq=20,"))
AT = "2026-12-27T01:30:00.000+09:00"


def parse(frame):
    monitor = mon.Monitor()
    lines = RAW.replace(FRAME, frame).splitlines(True)
    return [r for line in lines if (r := monitor.usb(AT, line))], monitor


@pytest.mark.parametrize("pin,channel", [(b"pc2", "j5"), (b"pc3", "j6")])
@pytest.mark.parametrize("raw,status", [
    (409207, "outside_rt_table"), (300953, "outside_rt_table"), (36398, "outside_rt_table"),
    (0, "adc_rail"), (409500, "adc_rail"),
])
def test_only_bad_temperature_is_omitted(pin, channel, raw, status):
    original, _ = parse(FRAME)
    rows, monitor = parse(re.sub(pin + rb"_x100=\d+", pin + f"_x100={raw}".encode(), FRAME))
    assert not monitor.issues and len(rows) == len(original) == 30
    expected = original[19]
    assert expected.pop(channel + "_c") > 0
    expected[channel + "_counts"] = raw / 100
    expected[channel + "_status"] = status
    # Includes the complete opposite channel, voltages, next nine sparse rows and recovery.
    assert rows == original


@pytest.mark.parametrize("bad", [
    FRAME.replace(b"seq=20", b"seq=21"), FRAME.replace(b"ms=2358", b"ms=2359"),
    FRAME.replace(b"valid=1", b"valid=0"), FRAME.replace(b"pc2_x100=", b"pc2_x100=-"),
    re.sub(rb"pc3_x100=\d+", b"pc3_x100=409501", FRAME), FRAME + FRAME,
])
def test_damaged_group_still_rejected(bad):
    rows, monitor = parse(bad)
    assert monitor.issues and 20 not in {r["seq"] for r in rows}
    assert [r["seq"] for r in rows if "temp_ms" in r] == [10, 30]
    assert rows[-1]["j5_status"] == rows[-1]["j6_status"] == "ok"


def test_missing_average_still_reported_separately():
    rows, monitor = parse(b"")
    assert monitor.issues == 1 and monitor.problem == "missing temperature"
    assert rows[19]["seq"] == 20 and "temp_ms" not in rows[19]
    assert not any(k.startswith(("j5_", "j6_")) for k in rows[19])
    assert [r["seq"] for r in rows if "temp_ms" in r] == [10, 30]


def test_bad_temperature_does_not_reset_isolated_current_reference(tmp_path):
    source = SOURCE / "imu_c45/run2"
    for name in ("rx.time", "status.jsonl"):
        (tmp_path / name).write_bytes((source / name).read_bytes())
    raw = (source / "raw.bin").read_bytes()
    raw, n = re.subn(rb"(TEMP_AVG,seq=200,ms=\d+,pc2_x100=)\d+,pc3_x100=\d+",
                     rb"\g<1>409207,pc3_x100=0", raw)
    assert n == 1
    (tmp_path / "raw.bin").write_bytes(raw)
    original, _ = mon.replay(source, True)
    rows, monitor = mon.replay(tmp_path, True)
    assert not monitor.issues and len(rows) == 434
    target = original[199]
    assert target["seq"] == 200 and "j3_delta_a" in target and "j4_delta_a" in target
    del target["j5_c"], target["j6_c"]
    target.update(j5_counts=4092.07, j6_counts=0, j5_status="outside_rt_table", j6_status="adc_rail")
    assert rows == original


def test_display_fault_then_recovery_timeout_wrap_and_restart(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PC.parent / "03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    rows, _ = parse(re.sub(rb"pc2_x100=\d+", b"pc2_x100=409207", FRAME))
    # Wrap between the good sample and the timeout, then start another boot.
    rows.append(dict(rows[-1], boot=2, ms=2**32-500, temp_ms=2**32-500))
    rows.extend(dict(pc_time=AT, boot=b, ms=t) for b, t in ((2, 499), (2, 500), (3, 510)))
    with Chrome(tmp_path) as chrome:
        chrome.page(mon.page(rows))
        cells = chrome.evaluate("""[0,9,19,28,29,31,32,33].map(n=>{
          jump(n);
          return [...$("motors").rows[5].cells].slice(1).map(cell=>cell.textContent);
        })""")
    assert cells[0] == ["수신 대기"] * 2
    assert cells[1] == [f"{rows[9][k]:.2f}" for k in ("j5_c", "j6_c")]
    assert cells[2] == cells[3] == ["환산 범위 밖", f"{rows[19]['j6_c']:.2f}"]
    assert cells[4] == cells[5] == [f"{rows[29][k]:.2f}" for k in ("j5_c", "j6_c")]
    assert cells[6] == ["갱신 지연"] * 2 and cells[7] == cells[0]


def test_live_view_and_csv_when_neither_temperature_is_usable(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PC.parent / "03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    rows, _ = parse(re.sub(rb"pc2_x100=\d+,pc3_x100=\d+", b"pc2_x100=0,pc3_x100=409207", FRAME))
    sample = rows[19:21]
    mon.save(sample, tmp_path/"monitor", [])
    with (tmp_path/"monitor.csv").open(encoding="utf-8-sig") as f:
        saved = list(csv.DictReader(f))
    assert list(saved[0]) == mon.COLUMNS
    assert saved[0]["j5_c"] == saved[0]["j6_c"] == ""
    assert float(saved[0]["j5_counts"]) == 0 and float(saved[0]["j6_counts"]) == 4092.07
    assert saved[0]["j5_status"] == "adc_rail" and saved[0]["j6_status"] == "outside_rt_table"
    assert not any(saved[1][k] for k in mon.COLUMNS if k.startswith(("j5_", "j6_", "temp_")))
    fake = 'window.fetch=async()=>({ok:true,json:async()=>({phase:"USB",age:0,rows:' + json.dumps(sample) + '})});'
    with Chrome(tmp_path) as chrome:
        chrome.page(mon.page().replace("<script>", "<script>" + fake))
        assert chrome.evaluate('online && $("motors").rows[5].cells[1].textContent') == "ADC 한계"
        assert "4092.07" in chrome.evaluate('$("motors").rows[5].cells[2].title')
        content = chrome.evaluate("""(async()=>{
          let result;
          URL.createObjectURL=blob=>{result=blob.text();return "blob:test"};
          HTMLAnchorElement.prototype.click=()=>{};
          $("csv").click();return result;
        })()""")
    browser = list(csv.DictReader(StringIO(content.lstrip("\ufeff"))))
    assert list(browser[0]) == mon.COLUMNS
    for a, b in zip(saved, browser, strict=True):
        for k in mon.COLUMNS:
            assert a[k] == b[k] or float(a[k]) == float(b[k])
