"""Compile the Markdown C blocks only on the PC. Never write into the board project."""
import csv
from decimal import Decimal
from pathlib import Path
import re
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STM = ROOT / "03_Firmware/stm32_uart_mvp"
DATA = ROOT / "assets/logs/pcb_design/2026-12-22_first_board"
sys.path.insert(0, str(DATA))
from replay_k1_states import CAPTURES, DOWN, UP, replay

FLAGS = ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-Wconversion",
         "-pedantic", "-O2", "-fsanitize=undefined", "-fno-sanitize-recover=all"]
MISSING = 2**32 - 1


def guide():
    text = (HERE / "README.md").read_text()
    sections = re.split(r"^## [1-6]\. ", text, flags=re.M)[1:]
    assert len(sections) == 6
    for section in sections:
        intro = section.split("```c\n")[0]
        assert re.findall(r"^\*\*(.+?)\*\*", intro, re.M) == ["역할", "연결", "변경", "교체 범위"]
        assert section.count("```c\n") == 1
    return re.findall(r"^```c\n(.*?)^```$", text, re.M | re.S)


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("c17")
    header, module, *edits = guide()
    main = (STM / "Core/Src/main.c").read_text()
    if "s_k1_voltage" in main:
        # After user entry, exercise the real source, including their wiring.
        header = (STM / "Core/Inc/k1_voltage.h").read_text()
        module = (STM / "Core/Src/k1_voltage.c").read_text()
    else:
        rows = main.splitlines(keepends=True)
        for number, code in zip((1117, 1034, 964, 82), edits, strict=True):
            assert rows[number - 1].rstrip() in code.splitlines()
            rows[number - 1] = code
        main = "".join(rows)
    (tmp / "k1_voltage.h").write_text(header)
    (tmp / "k1_voltage.c").write_text(module)
    (tmp / "main.c").write_text(main)
    return tmp


def test_cube_headers_and_main_syntax(source):
    args = ["gcc", "-std=gnu11", "-fsyntax-only", "-Wall", "-Werror",
            "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", STM / "Core/Inc", "-I", STM / "Core/Src"]
    for folder in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                   "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        args += ["-isystem", STM / "Drivers" / folder]
    subprocess.run([*args, source / "main.c"], check=True)


@pytest.fixture(scope="module")
def runner(source):
    exe = source / "replay"
    subprocess.run([*FLAGS, "-I", source, source / "k1_voltage.c", HERE / "replay.c",
                    "-o", exe], check=True)
    return exe


def run(runner, inputs, start_ms):
    data = str(start_ms) + "\n" + "".join(" ".join(map(str, r)) + "\n" for r in inputs)
    output = subprocess.check_output([runner], input=data, text=True)
    rows = list(csv.reader(output.splitlines()))
    assert len(rows) == len(inputs)
    return rows


def test_all_saved_samples(runner):
    total = 0
    for name in CAPTURES.values():
        inputs, expected = [], []
        for observation, r in replay(DATA / name):
            counts = [int(Decimal(r[key]) * 100)
                      for key in ("pa4_counts", "pb0_counts", "vrefint_counts")]
            inputs.append([r["seq"], r["board_ms"], r["vrefint_cal_counts"], *counts])
            uv = [str(int(Decimal(r[key]) * 1_000_000)) for key in ("vdda_v", UP, DOWN)]
            expected.append([r["seq"], r["board_ms"], *uv, observation.state, observation.reason])
        actual = run(runner, inputs, int(inputs[0][1]) - 100)
        for got, want in zip(actual, expected, strict=True):
            assert got == want, (name, got, want)
        total += len(actual)
    assert total == 11618


def test_references_and_extremes(runner):
    for cal, raw, ref, reason in [(0, 0, 150800, "adc_range"), (65535, 0, 1, "adc_range"),
                                  (1508, 0, 0, "zero_vrefint"), (4095, 0, 1, "reference_range"),
                                  (1508, 409501, 150800, "adc_range"),
                                  (1508, 0, 409501, "adc_range")]:
        rows = run(runner, [(1, 100, cal, raw, 0, ref)], 0)
        assert rows[0][2:] == [str(MISSING)] * 3 + ["INVALID", reason]
    maximum = run(runner, [(1, 100, 4095, 409500, 409500, 409500)], 0)
    assert maximum[0][2:] == ["3300000", "23997864", "23997864", "OUT_OF_RANGE", "input_range"]


def test_time_and_recovery(runner):
    seq_ms = [(MISSING, MISSING - 59), (0, 40), (1, 141), (2, 241), (3, 341),
              (5, 441), (6, 741), (7, 841), (8, 941), (8, 1041), (1, 100)]
    inputs = [(seq, ms, 1508, 0, 0, 150800) for seq, ms in seq_ms]
    rows = run(runner, inputs, MISSING - 159)
    assert [r[5] for r in rows] == ["PENDING", "BOTH_LOW", "INVALID", "PENDING",
        "BOTH_LOW", "INVALID", "STALE", "PENDING", "BOTH_LOW", "INVALID", "INVALID"]
    assert run(runner, [(1, 300, 1508, 0, 0, 150800)], 0)[0][5:] == ["STALE", "block_timeout"]


def test_single_step_disagreement_and_invalid_recovery(runner):
    values = [(215000, 0), (215000, 0), (195000, 0), (195000, 0),
              (0, 215000), (220000, 215000), (215000, 215000),
              (215000, 215000), (0, 0), (215000, 215000), (215000, 215000)]
    rows = run(runner, [(i, i * 100, 1508, up, down, 0 if i == 9 else 150800)
                        for i, (up, down) in enumerate(values, 1)], 0)
    assert [r[5:] for r in rows] == [
        ["PENDING", "J7_ONLY"], ["J7_ONLY", ""], ["PENDING", "voltage_step"], ["J7_ONLY", ""],
        ["REVIEW", "j8_only"], ["REVIEW", "pair_gap"], ["PENDING", "BOTH_HIGH"],
        ["BOTH_HIGH", ""], ["INVALID", "zero_vrefint"], ["PENDING", "BOTH_HIGH"],
        ["BOTH_HIGH", ""]]


def build_bench(source):
    main = (source / "main.c").read_text()
    data = main.split("/* USER CODE BEGIN PV */", 1)[1].split("#endif", 1)[0]
    (source / "bench_data.inc").write_text(data + "#endif\n")
    start = main.find("static bool k1_emit_change(")
    helper = "" if start < 0 else main[start:main.index("static void imu_boot_emit(", start)]
    (source / "bench_events.inc").write_text(helper)
    mock = source / "mock"
    mock.mkdir(exist_ok=True)
    (mock / "stm32f4xx_ll_adc.h").write_text(
        "#define VREFINT_CAL_ADDR (&cal)\n#define VREFINT_CAL_VREF 3300UL\n")
    loop = main.split("  uint32_t last_block = 0U;", 1)[1].split("#endif", 1)[0]
    (source / "bench_loop.inc").write_text("  uint32_t last_block = 0U;" + loop)
    exe = source / "bench"
    # The PC's unsigned long is wider than the STM32's. The harness uses 12-bit input.
    bench_flags = [f for f in FLAGS if f != "-Wconversion"]
    subprocess.run([*bench_flags, "-I", mock, "-I", source,
                    source / "k1_voltage.c", HERE / "bench.c", "-o", exe], check=True)
    return exe


def test_bench_wiring_and_uart(source):
    exe = build_bench(source)
    events = (source / "bench_events.inc").stat().st_size > 0
    lines = []
    for i in range(1, 11):
        lines.extend([f"ENC,seq={i},t_ms={i*100},tim3=123,tim5=123",
                      f"ADC_BLOCK,seq={i},ms={i*100},pa4_x100=215000,vrefint_x100=150800,"
                      "pb0_x100=200,pc0_x100=0,pc1_x100=0,pc2_x100=0,pc3_x100=0,valid=1"])
        if events and i <= 2:
            status = "PENDING,reason=J7_ONLY" if i == 1 else "J7_ONLY,reason=-"
            lines.append(f"K1_STATE,seq={i},ms={i*100},state={status},j7_uv=12599611,j8_uv=11721")
    lines.append("TEMP_AVG,seq=10,ms=1000,pc2_x100=0,pc3_x100=0,valid=1")
    for args, fault in [([], "block_timeout"), (["missed"], "missed_block")]:
        output = subprocess.check_output([exe, *args], timeout=5)
        expected = [*lines, f"ADC_BLOCK,valid=0,reason={fault}"]
        if events:
            end = "12,ms=1100,state=INVALID" if args else "10,ms=1300,state=STALE"
            expected.append(f"K1_STATE,seq={end},reason={fault},j7_uv={MISSING},j8_uv={MISSING}")
        assert output == "\r\n".join([*expected, ""]).encode("ascii")


def test_exact_boundaries(source):
    # Drive exact microvolt boundaries that a discrete ADC cannot always represent.
    unit = source / "edges.c"
    unit.write_text(r"""
#include <assert.h>
#include "k1_voltage.c"

int main(void)
{
    const char *why;
    assert(round_ratio(5, 2) == 2 && round_ratio(7, 2) == 4);
    assert(classify(50000, 50000, K1_PENDING, &why) == K1_BOTH_LOW);
    assert(classify(60000, 60000, K1_BOTH_LOW, &why) == K1_BOTH_LOW);
    assert(classify(60001, 60000, K1_BOTH_LOW, &why) == K1_UNRESOLVED);
    assert(classify(10000000, 55000, K1_BOTH_LOW, &why) == K1_UNRESOLVED);
    assert(classify(10000000, 60000, K1_J7_ONLY, &why) == K1_J7_ONLY);
    assert(classify(9999999, 0, K1_J7_ONLY, &why) == K1_UNRESOLVED);
    assert(classify(15900000, 16000000, K1_PENDING, &why) == K1_BOTH_HIGH);
    assert(classify(15899999, 16000000, K1_PENDING, &why) == K1_REVIEW);
    assert(classify(16000001, 16000000, K1_PENDING, &why) == K1_OUT_OF_RANGE);

    k1_voltage_monitor_t m;
    k1_voltage_begin(&m, 0U);
    k1_voltage_report_t r = {.seq = 1, .board_ms = 100, .j7_uv = 12000000};
    observe(&m, &r);
    assert(r.state == K1_PENDING);
    m.last = r;
    m.have_block = true;
    r.seq++;
    r.board_ms += 100;
    r.j7_uv += 100000;
    observe(&m, &r);
    assert(r.state == K1_J7_ONLY);
    m.last = r;
    m.have_block = true;
    r.seq++;
    r.board_ms += 100;
    r.j7_uv -= 100001;
    observe(&m, &r);
    assert(r.state == K1_PENDING && !strcmp(r.reason, "voltage_step"));
    return 0;
}
""")
    exe = source / "edges"
    subprocess.run([*FLAGS, unit, "-o", exe], check=True)
    subprocess.run([exe], check=True)
