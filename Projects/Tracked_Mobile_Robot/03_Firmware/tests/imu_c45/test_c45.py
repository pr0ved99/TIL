"""PC only. Inject the pins and I2C transactions before running the real scheduler."""
from pathlib import Path
import re
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from adc_link_host import CORE, adc_host


@pytest.fixture(scope="module")
def board():
    with adc_host(CORE, HERE / "stm.c") as exe:
        yield exe


def run(board, first="ARI", second="ARI", mode="normal", at=95, next_at=95):
    output = subprocess.check_output([board, mode, first, second, str(at), str(next_at)],
                                     cwd=board.parent, text=True, timeout=5)
    before, after = output.split("LOOP\n")
    logs = [x for x in before.splitlines() if x.startswith("IMU_START,")]
    assert logs and logs == [x for x in after.splitlines() if x.startswith("IMU_START,")]
    assert all(len(x) < 158 for x in logs)
    assert "reset_tx_fail" not in output and "IMU_RECOVERY," not in output
    assert "ENC_SELF_TEST,wrap=PASS,millirpm=PASS" in before
    assert "K1,seq=34," in after and "TEMP_AVG," in after
    result = after.splitlines()[-1].split()[1]
    assert "imu=" + result + ",usb_err=0" in after
    assert ("IMU_GYRO,rx_ms=" in after) == (result == "OK")
    assert ("IMU_GYRO,TX_OK" in before) == (result in ("OK", "no_report_1s"))
    events = [dict(v.split("=", 1) for v in x.split(",")[1:]) for x in logs]
    for i, event in enumerate(events, 1):
        assert int(event["try"]) == i and event["v"] == "45"
        assert set(event) == set("v try ms result int_ms io err busy rst int scl sda".split())
        if event["result"] == "set_tx_ok":
            assert event["io"] == event["err"] == event["busy"] == "0"
            assert event["scl"] == event["sda"] == event["rst"] == "1"
            assert 90 <= int(event["int_ms"]) <= 500
    return result, events, before


@pytest.mark.parametrize("script,at,mode", [
    ("ARI", 95, "normal"), ("AIR", 240, "normal"), ("ARI", 500, "normal"),
    ("ARI", 0, "normal"), ("ARI", 140, "wrap"), ("GARI", 105, "normal"),
    ("ZARI", 95, "normal"), ("AIARI", 95, "normal"), ("RIARI", 95, "normal"),
])
def test_sensor_must_reannounce(board, script, at, mode):
    state, events, text = run(board, script, mode=mode, at=at)
    assert state == "OK" and len(events) == 1 and "requests=1 " in text
    assert "reads=" + str(len(script)) + " " in text
    assert int(events[0]["int_ms"]) == max(at, 91)
    assert "IMU_PKT,len=276,ch=0" in text


@pytest.mark.parametrize("script,reason", [
    ("", "reset_int_timeout"), ("G", "reset_advert_timeout"),
    ("RI", "reset_advert_timeout"), ("AR", "ready_timeout"), ("AI", "ready_timeout"),
    ("AIAR", "ready_timeout"), ("AG", "ready_timeout"), ("E", "first_read_fail"),
    ("B", "first_read_fail"), ("T", "first_read_fail"), ("AE", "ready_read_fail"),
    ("C", "ready_packet_format"), ("X", "ready_packet_format"), ("M", "ready_packet_format"),
    ("Z" * 24, "reset_advert_timeout"),
])
@pytest.mark.parametrize("recovers", [True, False])
def test_bounded_retry(board, script, reason, recovers):
    state, events, text = run(board, script, "ARI" if recovers else script)
    assert [e["result"] for e in events] == [reason, "set_tx_ok" if recovers else reason]
    assert state == ("OK" if recovers else reason)
    assert f"requests={int(recovers)} " in text
    if "E" in script:
        assert events[0]["io"] == "1" and events[0]["err"] == "4"
    if script in ("B", "T"):
        assert int(events[0]["io"]) == (2 if script == "B" else 3)
    if not script:
        assert events[0]["int_ms"] == "0" and events[0]["int"] == "1"


@pytest.mark.parametrize("mode,reason,count,key", [
    ("rst_high", "rst_not_low", 1, "rst=1"), ("rst_low", "rst_held_low", 1, "rst=0"),
    ("scl_low", "scl_low", 2, "scl=0"), ("sda_low", "sda_low", 2, "sda=0"),
    ("stuck_busy", "i2c_busy", 2, "busy=1"), ("init_error", "i2c_init_fail", 2, "io=1"),
])
def test_bad_reset_or_bus(board, mode, reason, count, key):
    state, events, text = run(board, mode=mode)
    assert state == reason and len(events) == count and key in text
    assert "reads=0 requests=0" in text


@pytest.mark.parametrize("mode,first,reasons,state,writes", [
    ("normal", "ARF", ["init_failed"], "init_failed", 0),
    ("once_busy", "ARI", ["i2c_busy", "set_tx_ok"], "OK", 1),
    ("stop_pending", "ARI", ["set_tx_ok"], "OK", 1),
    ("stop_busy", "ARI", ["set_bus_busy", "set_bus_busy"], "set_bus_busy", 2),
    ("tx_retry", "ARI", ["set_tx_fail", "set_tx_ok"], "OK", 2),
    ("tx_fail", "ARI", ["set_tx_fail"] * 2, "set_tx_fail", 2),
    ("silent", "ARI", ["set_tx_ok"], "no_report_1s", 1),
])
def test_feature_transaction_and_report_are_separate(board, mode, first, reasons, state, writes):
    got, events, text = run(board, first, mode=mode)
    assert got == state and [e["result"] for e in events] == reasons
    assert f"requests={writes} " in text


def test_no_cross_attempt_initialization(board):
    state, events, text = run(board, "AR", "AI", "wrap")
    assert state == "ready_timeout" and len(events) == 2 and "requests=0 " in text


def test_pin_ownership_and_profile():
    ioc = (CORE.parent / "stm32_uart_mvp.ioc").read_text()
    assert "PB1.GPIO_Label=IMU_INT" in ioc and "PB1.Signal=GPIO_Input" in ioc
    assert "PB8.Signal=I2C1_SCL" in ioc and "PB9.Signal=I2C1_SDA" in ioc
    assert not re.search(r"^PC4\.|^Mcu\.Pin\d+=PC4$", ioc, re.M)
    assert "__HAL_RCC_GPIOC_CLK_ENABLE();" in (CORE / "Src/gpio.c").read_text()
    main = (CORE / "Src/main.c").read_text()
    assert main.count("imu_start_gyro();") == 1
    assert main.index("MX_I2C1_Init();") < main.index("imu_start_gyro();") < main.index("uart_mvp_init(&huart1);")


def test_original_fault_evidence():
    from .audit import history
    assert [(r["line"], r["previous_ok"], r["latched"], r["gyro_after"]) for r in history()] == [
        (175, 0, 979, 0), (1120, 0, 173, 0), (315, 100, 710, 0), (198, 34, 881, 0)]


def test_old_success_cannot_prove_new_reset():
    from .audit import BASE, inspect
    raw = (BASE / "air_link_c44_1/raw.bin").read_bytes()
    # Match the C-44.1 replay's verified record boundary. Preserve the original file.
    assert raw.index(b"IMU_GYRO,rx_ms=") == 1040
    report = inspect(raw[1040:])
    assert report["gyro"] == 995 and report["seq_gaps"] == 0
    assert report["failures"] == ["missing or unordered attempt"]


def test_usb_replay_does_not_count_as_another_start(board):
    from .audit import BASE, inspect
    # Synthetic join for parser testing only, not a C-45 board measurement.
    _, _, text = run(board, "", "ARI")
    traces = "".join(t + "\r\n" for t in text.splitlines() if t.startswith("IMU_START,")).encode()
    prior = (BASE / "air_link_c44_1/raw.bin").read_bytes()
    raw = traces + prior[prior.index(b"ENC,seq="):]
    raw = raw[:raw.rindex(b"\n")+1] + traces
    report = inspect(raw)
    assert not report["failures"] and len(report["attempts"]) == 2
    assert inspect(raw.replace(b"seq=9,x_mrad", b"seq=6,x_mrad", 1))["failures"]
    assert inspect(raw.replace(b"try=2", b"try=1", 1))["failures"]
    assert inspect(raw.replace(b",imu=OK,", b",imu=no_report_1s,", 1))["failures"]
    assert inspect(raw.replace(b"usb_err=0", b"usb_err=1", 1))["failures"]
    assert inspect(traces)["failures"]


def test_saved_blocks():
    from hashlib import sha256
    # The published line ranges and full digest identify C-45. Keep those
    # checks intact and require each exact block in today's scheduler too.
    current = (CORE / "Src/main.c").read_text()
    source = subprocess.check_output(
        ["git", "show", "d39dc7c6:./Src/main.c"], cwd=CORE, text=True)
    doc = (HERE / "README.md").read_text()
    sections = re.split(r"^## \d+\. ", doc, flags=re.M)[1:]
    fence = chr(96) * 3
    assert doc.count(fence+"c\n") == len(sections) == 3
    rows = source.splitlines(True)
    prev = 10000
    for part in sections:
        intro, raw = part.split(fence+"c\n")
        assert re.findall(r"^\*\*(.+?)\*\*", intro, re.M) == ["역할", "연결", "변경", "교체 범위"]
        a, b, c, d = map(int, re.search(
            r"main.c#L(\d+)-L(\d+).*?기준 (\d+)~(\d+)행", intro, re.S).groups())
        assert 1 <= c <= d < prev
        prev = c
        block = raw.split(fence, 1)[0]
        assert "".join(rows[a-1:b]) == block
        assert current.count(block) == 1
    assert sha256(source.encode()).hexdigest() in doc
