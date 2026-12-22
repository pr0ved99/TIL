"""Check the three C-29 Markdown replacements on a copy, or check the actual edits."""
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
from test_sensor_link_bench import CORE, native_fixture
from export_current_adc import read_current, export

EDITS = [("k1_runtime.inc", 113, 135), ("k1_runtime.inc", 77, 77), ("main.c", 778, 793)]
DATA = PROJECT / "assets/logs/mvp_measurements"
CAPTURES = sorted(DATA.glob("2026-12-08_e07_current_*/*_pin_voltage.csv"))


def layout(text):
    """Fold indentation and brace layout only for comparison. Keep USB literals exact."""
    return re.sub(r'"(?:\\.|[^"\\])*"|\s+',
                  lambda m: m[0] if m[0].startswith('"') else " ", text).strip()


def test_guide_comparison_preserves_wire_text():
    assert layout("for (i = 0;  i < n; ++i)\n  {") == layout("for (i = 0; i < n; ++i) {")
    assert layout('"CURRENT_ADC,  seq=%lu"') != layout('"CURRENT_ADC, seq=%lu"')
    assert layout('values[ADC_SLOT_PC0]') != layout('values[ADC_SLOT_PC1]')


def prepare_copy(destination):
    shutil.copytree(CORE, destination)
    sections = re.split(r"^## [1-3]\. ", (HERE / "README.md").read_text(), flags=re.M)[1:]
    saved = any("current_adc_take(" in (CORE / "Src" / name).read_text()
                for name in ("k1_runtime.inc", "main.c"))
    for (file, start, end), part in zip(EDITS, sections, strict=True):
        intro, body = part.split("```c\n")
        assert re.findall(r"^\*\*(.+?)\*\*", intro, re.M) == ["역할", "연결", "변경", "교체 범위"]
        assert file + f"#L{start}" + (f"-L{end}" if end != start else "") + ")" in intro
        code = body.split("```", 1)[0]
        path = destination / "Src" / file
        source = path.read_text()
        if saved:
            assert layout(code) in layout(source), (file, start, "saved code differs from guide")
        else:
            lines = source.splitlines(keepends=True)
            assert lines[start - 1].strip() in code and lines[end - 1].strip() in code
            lines[start - 1:end] = [code]
            path.write_text("".join(lines))


@pytest.fixture(scope="module")
def binary(tmp_path_factory):
    core = tmp_path_factory.mktemp("current") / "Core"
    prepare_copy(core)
    args = ["cc", "-std=gnu11", "-fsyntax-only", "-Wall", "-Werror",
            "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", core / "Inc"]
    for folder in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                   "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        args += ["-isystem", CORE.parent / "Drivers" / folder]
    subprocess.run([*args, core / "Src/main.c"], check=True, timeout=15)
    with native_fixture(core, "cc") as base:
        exe = base.parent / "c29"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Werror", "-O1", "-fsanitize=undefined",
                        "-fno-sanitize-recover=all", "-I", base.parent, "-I", TESTS,
                        "-I", TESTS / "k1_voltage_c24", HERE / "host.c", core / "Src/k1_voltage.c",
                        "-o", exe], check=True, timeout=20)
        yield exe


@pytest.mark.parametrize("path", CAPTURES, ids=lambda p: p.stem)
def test_replay_published_means(binary, path):
    with path.open() as source:
        expected = [r for r in csv.DictReader(source) if r["message"] == "ADC_BLOCK"]
    columns = ("pc0_counts", "pc1_counts", "vrefint_counts")
    samples = "".join(" ".join(str(int(Decimal(row[key])*100)) for key in columns) + "\n"
                      for row in expected)
    raw = subprocess.check_output([binary], input=samples.encode(), timeout=8)
    rows = read_current(BytesIO(raw))
    assert len(rows) == len(expected) > 0
    for i, (row, ref) in enumerate(zip(rows, expected, strict=True), 1):
        assert (row["seq"], row["board_ms"]) == (i, i * 100)
        for key in (*columns, "vdda_v", "pc0_pin_v", "pc1_pin_v"):
            assert Decimal(row[key]) == Decimal(ref[key])


@pytest.mark.parametrize("case", ["normal", "wrap", "seq_wrap", "both_high", "uart_busy", "multi"])
def test_integrated(binary, case):
    raw = subprocess.check_output([binary, case], timeout=5)
    rows = read_current(BytesIO(raw))
    assert len(rows) == 12 and raw.count(b"SENSOR_LINK,") == 13
    assert all(r["pc0_counts"] == "1111.00" and r["pc1_counts"] == "2222.00" for r in rows)


@pytest.mark.parametrize("case,why", [
    ("no_block", "block_timeout"), ("zero_ref", "zero_vrefint"), ("timer_start", "tim2_start"),
    ("adc_error", "adc_or_dma_error"), ("overwrite", "block_changed"), ("missed", "missed_block")])
def test_fault_no_stale_values(binary, case, why):
    raw = subprocess.check_output([binary, case], timeout=5)
    faults = [line for line in raw.splitlines() if b"CURRENT_ADC," in line and b"valid=0" in line]
    assert len(faults) == 1 and why.encode() in faults[0] and b"pc0" not in faults[0]
    with pytest.raises(ValueError, match=why):
        read_current(BytesIO(raw))


SAMPLE = (b"CURRENT_ADC,seq=7,ms=700,pc0_x100=204750,pc1_x100=202500,"
          b"vrefint_x100=150800,cal=1508,valid=1\r\n")


@pytest.mark.parametrize("bad", [
    b"", SAMPLE[:-1], SAMPLE + SAMPLE, SAMPLE.replace(b"cal=1508", b"cal=0"),
    SAMPLE.replace(b"150800", b"100000"), SAMPLE.replace(b"204750", b"409501"),
    SAMPLE.replace(b"pc1", b"pc0"), SAMPLE.replace(b"seq=7", b"seq=4294967296"),
    SAMPLE + SAMPLE.replace(b"seq=7", b"seq=8"), b"ENC,seq=1," + SAMPLE,
])
def test_reject_malformed(bad):
    with pytest.raises(ValueError):
        read_current(BytesIO(bad))


def test_csv(tmp_path):
    raw = tmp_path / "raw.bin"
    raw.write_bytes(SAMPLE)
    output = tmp_path / "zero.csv"
    row, = export(raw, output, {})
    assert row["pc0_pin_v"] == "1.650000" and "bench_a" not in output.read_text()
    with pytest.raises(FileExistsError):
        export(raw, output, {})
    row, = export(raw, tmp_path / "load.csv", {"pc0": 1.606})
    assert row["pc0_bench_a"] == "1.000000" and "pc1_bench_a" not in row
    with pytest.raises(ValueError):
        export(raw, tmp_path / "bad.csv", {"pc1": float("nan")})
