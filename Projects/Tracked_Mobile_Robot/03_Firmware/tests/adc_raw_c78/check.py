"""C-78. Run STM32 user sections with native PC mocks. No MCU build, ports or network."""
import argparse
from pathlib import Path
import random
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
LOGS = PROJECT / "assets/logs/pcb_design/2026-12-22_first_board"
DEMO = LOGS / "adc_raw_c78/simulation.html"
sys.path[:0] = [str(HERE.parent), str(PROJECT / "04_PC_Serial_Control/tools"), str(LOGS)]
from test_sensor_link_bench import CORE
from adc_link_host import adc_host
from adc_budget_c75.verify import peaks, settings
from adc_quality import Reader, TAGS, decode
from adc_raw import SCANS, TAG, PACKETS, read, page
from monitor_c46 import Monitor


def guide():
    text = (HERE / "README.md").read_text()
    sections = re.split(r"^## \d+\. ", text, flags=re.M)[1:]
    assert len(sections) == text.count("```c\n") == 4
    # The C-78 guide reconstructs its own saved revision. The runtime mocks
    # and compiler checks below still use the working tree, including C-88.
    before, reference = {}, {}
    for section in sections:
        intro, tail = section.split("```c\n")
        assert re.findall(r"^\*\*(.+?)\*\*", intro, re.M) == ["역할", "연결", "변경", "교체 범위"]
        body = tail.split("```", 1)[0]
        orig, actual = re.findall(r"\]\(\.\./\.\./stm32_uart_mvp/Core/Src/([\w.]+)#L(\d+)-L(\d+)\)", intro)
        name, a, b = orig
        assert name == actual[0] and f"기준 {a}~{b}행" in intro
        if name not in before:
            before[name] = subprocess.check_output(
                ["git", "show", "5db4e267:./Src/"+name], cwd=CORE, text=True).splitlines(True)
            reference[name] = subprocess.check_output(
                ["git", "show", "7fd89db1:./Src/"+name], cwd=CORE, text=True)
        before[name][int(a)-1:int(b)] = [body]
        now = reference[name].splitlines(True)
        assert "".join(now[int(actual[1])-1:int(actual[2])]) == body
    for name, lines in before.items():
        assert reference[name] == "".join(lines)
    for path in re.findall(r"\]\(([^#)]+)", text):
        assert (HERE / path).is_file(), path


def modes():
    args = ["cc", "-std=gnu11", "-fsyntax-only", "-Wall", "-Werror",
            "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", CORE / "Inc"]
    for inc in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        args += ["-isystem", CORE.parent / "Drivers" / inc]
    for air in (0, 1):
        for quality in (0, 1):
            for raw in (0, 1):
                output = subprocess.run([*args, f"-DTMR_AIR48_ENABLED={air}",
                    f"-DTMR_ADC_QUALITY_ENABLED={quality}", f"-DTMR_ADC_RAW_ENABLED={raw}",
                    CORE / "Src/main.c"], capture_output=True, text=True, timeout=15)
                if raw and not quality:
                    assert output.returncode and "ADCR1 requires" in output.stderr
                elif air and quality:
                    assert output.returncode and "ADC quality requires" in output.stderr
                else:
                    assert not output.returncode, output.stderr


def inputs(seed=78):
    r = random.Random(seed)
    for i in range(SCANS):
        if seed == 78:
            # Deliberate J3 step pair and a smaller, slower J5 drift.
            yield (r.randrange(7), 1502+r.randrange(-2, 3), r.randrange(5),
                   2048 + ({88: 31, 89: -31}.get(i, r.randrange(-3, 4))),
                   2046+r.randrange(-5, 6), 2148+i//40+r.randrange(-1, 2),
                   2159+r.randrange(-2, 3))
        else:
            yield (r.randrange(4096), 1502, *(r.randrange(4096) for _ in range(5)))


def run(exe, case="normal", seed=78):
    rows = tuple(inputs(seed))
    data = " ".join(str(n) for row in rows for n in row).encode()
    return subprocess.check_output([exe, case], input=data, timeout=10).splitlines(True)


def streams():
    with TemporaryDirectory() as tmp:
        wrapper = Path(tmp) / "off.c"
        wrapper.write_text('#define TMR_ADC_RAW_ENABLED 0\n#include "' + str(HERE/"host.c") + '"\n')
        with adc_host(CORE, wrapper) as exe:
            legacy = run(exe)
        assert not any(line.startswith(TAG) for line in legacy)
    with adc_host(CORE, HERE / "host.c") as exe:
        lines = run(exe)
        snap = read(lines)
        assert snap.rows == tuple(inputs()) and len(snap.binary()) == 2800
        assert [line for line in lines if not line.startswith(TAG)] == legacy
        records = [line for line in lines if line.startswith(TAG)]
        assert len(records) == PACKETS and list(map(len, records)) == [184]+[148]*39
        assert len([line for line in lines if line.startswith(b"TEMP_AVG,")]) == 30
        monitor = Monitor(adc=Reader())
        for line in lines:
            ms = 458 + len(monitor.adc.events)*100
            monitor.usb(f"2026-12-28T00:00:{ms//1000:02d}.{ms%1000:03d}+09:00", line)
        assert not monitor.issues and len(monitor.adc.events) == 300, monitor.problem
        assert all(e["kind"] == "summary" and e["paired"] for e in monitor.adc.events)
        for seed in (3, 37, 482, 4095):
            assert read(run(exe, seed=seed)).rows == tuple(inputs(seed))
        for case, count in [("zero_ref", 0), ("overwrite", 0), ("adcq_usb_fail", 0),
                            ("backlog", 0), ("late", 0), ("adcr_usb_fail", 3), ("dma_off", 6)]:
            bad = run(exe, case)
            assert sum(line.startswith(TAG) for line in bad) == count, case
            if case in ("overwrite", "dma_off"):
                diagnostics = [decode(line) for line in bad if line.startswith(TAGS)]
                assert diagnostics[-1]["kind"] == "fault" and diagnostics[-1]["reason"] == (
                    "block_changed" if case == "overwrite" else "adc_or_dma_error")
            try:
                read(bad)
            except ValueError:
                continue
            raise AssertionError("accepted " + case)
        print("Legacy rows unchanged, C-78 extra bytes", sum(map(len, records)))
        return page(snap, simulation=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-demo", action="store_true")
    options = parser.parse_args()
    settings()
    modes()
    html = streams()
    if options.write_demo:
        DEMO.parent.mkdir(parents=True, exist_ok=True)
        DEMO.write_text(html, encoding="utf-8")
    assert html == DEMO.read_text(encoding="utf-8")
    guide()
    print("Previous C-76 bytes and peaks (100 ms / 1 s)", peaks(LOGS / "adc_diag_c76/sensor_on"))
    print("C-78 PC PASS · guide, 8 flag combinations, 5 snapshots, 7 failures, 300 paired summaries")
