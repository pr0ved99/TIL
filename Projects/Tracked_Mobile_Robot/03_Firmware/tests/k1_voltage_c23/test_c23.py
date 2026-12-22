"""C-23 pre-integration baselines. Saved bytes and a native PC mock only."""
from io import BytesIO
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import sys

TESTS = Path(__file__).resolve().parents[1]
PROJECT = TESTS.parents[1]
CAPTURE = PROJECT / "assets/logs/pcb_design/2026-12-22_first_board/adc_k1_relay_202419.bin"
sys.path.insert(0, str(PROJECT / "04_PC_Serial_Control/tools"))
from check_k1_events import check_capture
from k1_voltage import VoltageMonitor


def test_c22_serial_budget():
    """Group the recorded CRLF lines emitted for each completed ADC block."""
    raw = CAPTURE.read_bytes()
    assert len(check_capture(BytesIO(raw), 1508)) == 15
    groups = []
    for line in BytesIO(raw):
        if not line.endswith(b"\n"):
            # The file ends before the final encoder line terminator.
            assert line.startswith(b"ENC,seq=5180,") and line.endswith(b"\r")
            continue
        if line.startswith(b"ENC,"):
            groups.append([])
        if groups:
            groups[-1].append(line)
    assert len(groups) == 5179
    for seq, group in enumerate(groups, 1):
        assert group[0].startswith(f"ENC,seq={seq},".encode())
        assert group[1].startswith(f"ADC_BLOCK,seq={seq},".encode())
        assert all(row.startswith((b"TEMP_AVG,", b"IMU_BOOT,", b"K1_STATE,")) for row in group[2:])

    sizes = [sum(map(len, group)) for group in groups]
    assert (min(sizes), median(sizes), max(sizes)) == (172, 186, 337)
    # 115200 baud, 8N1. This estimates wire time, not elapsed time on the MCU.
    def over(ms):
        return sum(size * 10 * 1000 > 115200 * ms for size in sizes)

    assert over(5) == len(groups)
    assert over(20) == 531
    peak = sizes.index(max(sizes))
    assert peak + 1 == 2860
    assert [len(row) for row in groups[peak]] == [40, 149, 69, 79]
    print(f"C-22 {len(groups)} blocks, {over(20)} over 20 ms, "
          f"peak {sizes[peak]} B = {sizes[peak] * 10_000 / 115200:.3f} ms")


def test_reading_the_clock_one_ms_late_changes_the_verdict():
    """Same stable input, same sequence, one simulated delayed main-loop read."""
    def replay(times):
        monitor = VoltageMonitor()
        states = [monitor.update(i, t, 15000, 9500).state
                  for i, t in enumerate(times, 1)]
        assert monitor.poll(899).state == "BOTH_LOW"
        assert monitor.poll(900).state == "STALE"
        return states

    assert replay([100, 200, 300, 400, 500, 600]) == ["PENDING"] + ["BOTH_LOW"] * 5
    assert replay([100, 200, 301, 400, 500, 600]) == [
        "PENDING", "BOTH_LOW", "INVALID", "INVALID", "PENDING", "BOTH_LOW"]


def test_inhibited_sensor_link_before_integration(tmp_path):
    """Use only a temporary profile. The installed ADC bench stays as-is."""
    core = tmp_path / "Core"
    shutil.copytree(TESTS.parent / "stm32_uart_mvp/Core", core)
    for path, switches in (
        (core / "Src/main.c", {"TMR_ADC_BENCH_ENABLED": 0}),
        (core / "Inc/main.h", {"TMR_SENSOR_LINK_BENCH_ENABLED": 1,
                              "TMR_DUTY_BENCH_ENABLED": 0,
                              "TMR_GYRO_STREAM_ENABLED": 1,
                              "TMR_LINK_DIAGNOSTICS_ENABLED": 1}),
    ):
        text = path.read_text(encoding="utf-8")
        for switch, value in switches.items():
            text, count = re.subn(rf"^(#define[ \t]+{switch}[ \t]+)[01]U\b",
                                  rf"\g<1>{value}U", text, flags=re.M)
            assert count == 1, switch
        path.write_text(text, encoding="utf-8")
    subprocess.run([sys.executable, "-B", TESTS / "test_sensor_link_bench.py",
                    "--core", core], check=True, timeout=90)
