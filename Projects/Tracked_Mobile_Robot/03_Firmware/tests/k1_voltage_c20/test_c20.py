"""Check the four Markdown edits in a temporary tree or test the saved STM32 code."""
import csv
from decimal import Decimal
from pathlib import Path
import re
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "k1_voltage_c17"))
import test_c17 as bench
from replay_k1_states import replay

GUIDE = (HERE / "README.md").read_text()
LOG = bench.DATA / "adc_k1_transition_194457.log"
RELAY_CAPTURE = bench.DATA / "adc_k1_relay_202419.bin"
CHECK_EVENTS = bench.ROOT / "04_PC_Serial_Control/tools/check_k1_events.py"
EDITS = [(1139, 1142), (1129, 1131), (1049, 1049), (478, 480)]


def read_edits():
    sections = re.split(r"^## [1-4]\. ", GUIDE, flags=re.M)[1:]
    for (start, end), part in zip(EDITS, sections, strict=True):
        intro, code = part.split("```c\n")
        assert re.findall(r"^\*\*(.+?)\*\*", intro, re.M) == ["역할", "연결", "변경", "교체 범위"]
        assert f"main.c#L{start}" + (f"-L{end}" if end != start else "") + ")" in intro
        yield start, end, code.split("```", 1)[0]


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("c20")
    core = bench.STM / "Core"
    for rel in ("Inc/k1_voltage.h", "Src/k1_voltage.c"):
        (tmp / Path(rel).name).write_bytes((core / rel).read_bytes())
    main = (core / "Src/main.c").read_text()
    edits = list(read_edits())
    if "k1_emit_change" not in main:
        lines = main.splitlines(keepends=True)
        for start, end, code in edits:
            assert lines[start - 1].strip() in code
            assert lines[end - 1].strip() in code
            lines[start - 1:end] = [code]
        main = "".join(lines)
    assert main.count("k1_emit_change(") == 3
    (tmp / "main.c").write_text(main)
    return tmp


def test_adc_branch(source):
    bench.test_cube_headers_and_main_syntax(source)
    bench.test_bench_wiring_and_uart(source)
    output = subprocess.check_output([source / "bench", "uart_error"], timeout=5)
    assert output.splitlines()[-2:] == [
        b"ADC_BLOCK,valid=0,reason=k1_uart",
        b"K1_STATE,seq=1,ms=100,state=INVALID,reason=k1_uart,j7_uv=4294967295,j8_uv=4294967295"]


@pytest.fixture(scope="module")
def sender(source):
    bench.build_bench(source)
    exe = source / "events"
    subprocess.run([*bench.FLAGS, "-I", source, source / "k1_voltage.c",
                    HERE / "events.c", "-o", exe], check=True)
    return exe


def send(exe, inputs):
    body = f"{inputs[0][1]-100}\n" + "".join(" ".join(map(str, r)) + "\n" for r in inputs)
    out = subprocess.check_output([exe], input=body.encode(), timeout=10)
    assert out.endswith(b"\r\n")
    return out.decode("ascii").split("\r\n")[:-1]


def replay_inputs(log):
    values = []
    for _, row in replay(log):
        counts = [int(Decimal(row[key]) * 100)
                  for key in ("pa4_counts", "pb0_counts", "vrefint_counts")]
        values.append((int(row["seq"]), int(row["board_ms"]), row["vrefint_cal_counts"], *counts))
    return values


def test_c19_transitions(sender, tmp_path):
    values = replay_inputs(LOG)
    events = send(sender, values)
    with LOG.with_suffix(".csv").open() as stream:
        reference = list(csv.DictReader(stream))
    assert len(values) == 2274 and len(events) == len(reference) == 18
    preview = GUIDE.split("```text\n")[1].split("```", 1)[0].splitlines()
    assert events[6:8] == preview
    mixed = tmp_path / "usb.bin"
    lookup = {int(r["first_seq"]): event for r, event in zip(reference, events, strict=True)}
    with mixed.open("wb") as stream:
        for i, frame in enumerate(LOG.read_bytes().splitlines(), 1):
            stream.write(frame + b"\r\n")
            if i in lookup:
                stream.write(lookup[i].encode("ascii") + b"\r\n")
    output = subprocess.check_output([sys.executable, "-B", CHECK_EVENTS, mixed,
                                      "--vrefint-cal", "1508"], text=True)
    for got, want in zip(csv.DictReader(output.splitlines()), reference, strict=True):
        assert (got["seq"], got["ms"], got["state"], got["reason"]) == (
            want["first_seq"], want["first_ms"], want["pc_state"], want["reason"] or "-")


def test_c22_relay_usb_capture(sender):
    """Compare the PC build and the independent reader with one real STM32 boot."""
    raw = RELAY_CAPTURE.read_bytes().splitlines(keepends=True)
    adc = [line.rstrip(b"\r\n") for line in raw if line.startswith(b"ADC_BLOCK,")]
    log = RELAY_CAPTURE.with_suffix(".log")
    assert len(adc) == 5179
    assert adc == log.read_bytes().splitlines()
    recorded = [line for line in raw if line.startswith(b"K1_STATE,")]
    assert len(recorded) == 15
    replayed = send(sender, replay_inputs(log))
    assert [line.encode("ascii") + b"\r\n" for line in replayed] == recorded

    output = subprocess.check_output([sys.executable, "-B", CHECK_EVENTS, RELAY_CAPTURE,
                                      "--vrefint-cal", "1508"])
    assert output == RELAY_CAPTURE.with_suffix(".csv").read_bytes()


def test_reason_only_and_invalid(sender):
    # Two consecutive REVIEW states have different reasons. Only the third repeats.
    rows = [(0, 215000, 150800), (220000, 215000, 150800), (220000, 215000, 150800),
            (0, 0, 0), (0, 0, 150800), (0, 0, 150800)]
    events = send(sender, [(i, i * 100, 1508, *row) for i, row in enumerate(rows, 1)])
    assert [s.split(",")[3:5] for s in events] == [
        ["state=REVIEW", "reason=j8_only"], ["state=REVIEW", "reason=pair_gap"],
        ["state=INVALID", "reason=zero_vrefint"], ["state=PENDING", "reason=BOTH_LOW"],
        ["state=BOTH_LOW", "reason=-"]]
    assert "seq=4,ms=400" in events[2]
    assert events[2].endswith("j7_uv=4294967295,j8_uv=4294967295")
