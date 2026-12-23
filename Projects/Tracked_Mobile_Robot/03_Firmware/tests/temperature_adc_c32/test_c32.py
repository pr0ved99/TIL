"""Exercise the C-32 guide on a private Core copy, or verify both saved edits."""
import csv
from decimal import Decimal
from io import BytesIO
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
PROJECT = HERE.parents[2]
sys.path[:0] = [str(TESTS), str(PROJECT / "04_PC_Serial_Control/tools")]
from test_sensor_link_bench import CORE
from adc_link_host import adc_host, layout
from export_current_adc import read_current
from export_temperature_adc import export, read_temperature


DATA = PROJECT / "assets/logs/mvp_measurements/2026-12-08_e07_ntc"
CAPTURES = sorted(DATA.glob("substitution*_pin_voltage.csv"))
EDITS = [(143, 172, "k1_service_poll"), (77, 105, "current_adc_take")]


def prepare_copy(core):
    shutil.copytree(CORE, core)
    path = core / "Src/k1_runtime.inc"
    source = path.read_text()
    saved = any(marker in source for marker in ("s_temp_adc", "TEMP_AVG", "ADC_SLOT_PC2"))
    guide = (HERE / "README.md").read_text()
    sections = re.split(r"^## [12]\. ", guide, flags=re.M)[1:]
    assert guide.count("```c\n") == 2
    for (start, end, function), part in zip(EDITS, sections, strict=True):
        intro, body = part.split("```c\n")
        assert function + "()" in intro.splitlines()[0]
        assert re.findall(r"^\*\*(.+?)\*\*", intro, re.M) == ["역할", "연결", "변경", "교체 범위"]
        assert f"k1_runtime.inc#L{start}-L{end})" in intro
        code = body.split("```", 1)[0]
        if saved:
            assert layout(source).count(layout(code)) == 1, (function, "check saved C-32 edits")
        else:
            lines = source.splitlines(keepends=True)
            assert lines[start - 1].strip() in code and lines[end - 1].strip() in code
            assert function in source
            lines[start - 1:end] = [code]
            source = "".join(lines)
    if not saved:
        path.write_text(source)
    return saved


@pytest.fixture(scope="module")
def binary(tmp_path_factory):
    core = tmp_path_factory.mktemp("temperature") / "Core"
    saved = prepare_copy(core)
    print("C-32 saved firmware" if saved else "C-32 Markdown on temporary Core copy")
    with adc_host(core, HERE / "host.c") as exe:
        yield exe


def run_blocks(binary, blocks):
    raw = "".join(f"{left} {right} {ref}\n" for left, right, ref in blocks)
    return subprocess.check_output([binary], input=raw.encode(), timeout=10)


@pytest.mark.parametrize("case", ["normal", "wrap", "seq_wrap", "uart_busy", "both_high", "multi"])
def test_streams_and_drive_inhibit(binary, case):
    raw = subprocess.check_output([binary, case], timeout=5)
    current = read_current(BytesIO(raw))
    avg, = read_temperature(BytesIO(raw))
    assert len(current) == 12 and raw.count(b"SENSOR_LINK,") == 13
    assert (avg["pc2_counts"], avg["pc3_counts"]) == ("3333.00", "4095.00")
    assert avg["pc3_ntc_status"] == "adc_rail"
    assert avg["source_line"] == current[9]["source_line"] + 1


@pytest.mark.parametrize("case,reason", [
    ("missed", "missed_block"), ("no_block", "block_timeout"), ("delayed", "discontinuity"),
    ("overwrite", "block_changed"), ("adc_error", "adc_or_dma_error"), ("timer_start", "tim2_start")])
def test_bad_input(binary, case, reason):
    raw = subprocess.check_output([binary, case], timeout=5)
    assert b"TEMP_AVG" not in raw
    with pytest.raises(ValueError, match=reason):
        read_temperature(BytesIO(raw))


def test_busy_and_short_buffers(binary):
    assert run_blocks(binary, []) == b""


def test_invalid_tenth_restarts_window(binary):
    raw = run_blocks(binary, [(200, 400, 150800)] * 9 + [(200, 400, 0)]
                     + [(600, 800, 150800)] * 10)
    assert raw.count(b"TEMP_AVG") == 1
    assert b"TEMP_AVG,seq=20,ms=2000,pc2_x100=300,pc3_x100=400,valid=1\r\n" in raw
    with pytest.raises(ValueError, match="zero_vrefint"):
        read_temperature(BytesIO(raw))


def test_round_only_once(binary):
    raw = run_blocks(binary, [(200001, 400000, 150800)] * 9 + [(200000, 400010, 150800)]
                     + [(819000, 0, 150800)] * 10)
    first, second = read_temperature(BytesIO(raw))
    assert (first["pc2_counts"], first["pc3_counts"]) == ("1000.00", "2000.01")
    assert (second["pc2_counts"], second["pc3_counts"]) == ("4095.00", "0.00")


@pytest.mark.parametrize("path", CAPTURES, ids=lambda p: p.stem)
def test_resistor_replay(binary, path):
    assert len(CAPTURES) == 6
    with path.open() as source:
        records = list(csv.DictReader(source))
    blocks = {int(r["seq"]): r for r in records if r["message"] == "ADC_BLOCK"}
    averages = [r for r in records if r["message"] == "TEMP_AVG" and int(r["seq"]) - 9 >= min(blocks)]
    # The original files begin mid-window and retain only rounded means.
    def scans():
        for avg in averages:
            for i in range(int(avg["seq"]) - 9, int(avg["seq"]) + 1):
                r = blocks[i]
                yield int(Decimal(r["pc2_counts"])*200), int(Decimal(r["pc3_counts"])*200), 150800
    actual = read_temperature(BytesIO(run_blocks(binary, scans())))
    assert len(actual) == len(averages) > 0
    for row, ref in zip(actual, averages, strict=True):
        for key in ("pc2_counts", "pc3_counts"):
            assert abs(Decimal(row[key]) - Decimal(ref[key])) <= Decimal("0.01")


@pytest.fixture(scope="module")
def streams(binary):
    return run_blocks(binary, [(409600, 819000, 150800)] * 30)


def test_bad_records(streams):
    lines = streams.splitlines(keepends=True)
    i = next(i for i, line in enumerate(lines) if line.startswith(b"TEMP_AVG"))
    a = lines[i]
    damaged = [a[:-1], a.replace(b"seq=10", b"seq=11"), a.replace(b"ms=1000", b"ms=1001"),
               a.replace(b"409500", b"409501"), a.replace(b"valid=1", b"valid=0"),
               a.replace(b"pc3", b"pc2"), b"", a+a, b"ENC,seq=1\r\n"+a]
    for raw in [streams.replace(a, value, 1) for value in damaged] + [
            streams.replace(lines[i-1], b""), streams[:streams.rindex(b"TEMP_AVG")], a, b""]:
        with pytest.raises(ValueError):
            read_temperature(BytesIO(raw))


def test_export_late_start(streams, tmp_path):
    capture = tmp_path / "raw.bin"
    capture.write_bytes(streams[streams.index(b"CURRENT_ADC,seq=4,"):])
    output = tmp_path / "temp.csv"
    rows = export(capture, output, {"pc2": 10000, "pc3": 10000})
    assert [r["observed_blocks"] for r in rows] == [7, 10, 10]
    with output.open() as source:
        first, second, last = csv.DictReader(source)
    assert first["pc2_bench_c"] == "" and second["pc2_bench_c"] == "25.00000"
    assert last["pc3_ntc_status"] == "adc_rail" and last["pc3_bench_c"] == ""
    raw = tmp_path / "only.csv"
    export(capture, raw, {})
    assert "bench_c" not in raw.read_text()
    with pytest.raises(FileExistsError):
        export(capture, output, {})
    for value in (0, -1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            export(capture, tmp_path / "bad.csv", {"pc3": value})
    capture.write_bytes(streams.replace(b"204800", b"409490"))
    outside = export(capture, tmp_path / "out.csv", {"pc2": 10000})
    assert outside[0]["pc2_ntc_status"] == "outside_rt_table"
    capture.write_bytes(streams.replace(b"valid=1", b"valid=0"))
    with pytest.raises(ValueError):
        export(capture, tmp_path / "bad.csv", {})
    assert not (tmp_path / "bad.csv").exists()


if __name__ == "__main__":
    # Run all affected tests on the same temporary firmware, including tests
    # that normally import the saved Core before constructing their fixtures.
    from tempfile import TemporaryDirectory
    import test_sensor_link_bench as sensor

    with TemporaryDirectory(prefix="tmr-c32-") as work:
        candidate = Path(work) / "stm32_uart_mvp/Core"
        saved = prepare_copy(candidate)
        print("C-32 source:", "saved" if saved else "guide on temporary copy", flush=True)
        (candidate.parent / "Drivers").symlink_to(CORE.parent / "Drivers", target_is_directory=True)
        sensor.CORE = candidate
        suites = ("k1_voltage_c24", "k1_voltage_c25", "k1_voltage_c28",
                  "current_adc_c29", "temperature_adc_c32")
        sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", *(str(TESTS / x) for x in suites)]))
