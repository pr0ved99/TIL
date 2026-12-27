"""C-76. Test the guide on a PC-only copy, without compiling a board image."""
import argparse
import difflib
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
sys.path[:0] = [str(HERE.parent), str(FW.parent / "04_PC_Serial_Control/tools")]
from adc_link_host import adc_host
from test_sensor_link_bench import CORE
from adc_quality import Reader, TAGS, decode
from export_sensor_link import K1
from export_current_adc import read_current
import monitor_c46 as monitor

BASE = "244b936b"
DEMO = FW.parent / "assets/logs/pcb_design/2026-12-22_first_board/adc_diag_c76/simulation.html"


def render():
    doc = (HERE / "README.md").read_text()
    sections = re.split(r"^## \d+\. ", doc, flags=re.M)[1:]
    assert len(sections) == doc.count("```c\n") == 6
    files, positions, limit = {}, [], {}
    for section in sections:
        intro, rest = section.split("```c\n")
        assert re.findall(r"^\*\*(.+?)\*\*", intro, re.M) == ["역할", "연결", "변경", "교체 범위"]
        body = rest.split("```", 1)[0]
        orig, final = re.findall(r"\]\(\.\./\.\./stm32_uart_mvp/Core/Src/([\w.]+)#L(\d+)-L(\d+)\)", intro)
        name, a, b = orig
        assert name == final[0] and f"기준 {a}~{b}행" in intro
        if name not in files:
            source = subprocess.check_output(
                ["git", "show", BASE + ":./Src/" + name], cwd=CORE, text=True)
            files[name] = source.splitlines(True)
        a, b = int(a), int(b)
        assert 1 <= a <= b < limit.get(name, len(files[name])+1)
        limit[name] = a
        files[name][a-1:b] = [body]
        positions.append((name, int(final[1]), int(final[2]), body))
    assert set(files) == {"main.c", "k1_runtime.inc"}
    result = {k: "".join(v) for k, v in files.items()}
    for name, start, end, body in positions:
        assert "".join(result[name].splitlines(True)[start-1:end]) == body, name
    for path in re.findall(r"\]\(([^#)]+)", doc):
        assert (HERE / path).is_file(), path
    return result


def syntax(core, air, diag):
    args = ["cc", "-std=gnu11", "-fsyntax-only", "-Wall", "-Werror",
            "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", core / "Inc", "-I", CORE / "Src",
            f"-DTMR_ADC_QUALITY_ENABLED={diag}", f"-DTMR_AIR48_ENABLED={air}"]
    for inc in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        args += ["-isystem", CORE.parent / "Drivers" / inc]
    test = subprocess.run([*args, core / "Src/main.c"], capture_output=True, text=True, timeout=15)
    if air and diag:
        assert test.returncode and "ADC quality requires the drive-inhibited" in test.stderr
    else:
        assert test.returncode == 0, test.stderr


def run(exe, name):
    output = subprocess.check_output([exe, name], timeout=10)
    lines = output.splitlines(True)
    events = [decode(s) for s in lines if s.startswith(TAGS)]
    return lines, events


def demo(lines):
    """Feed the captured host bytes to the normal monitor with a synthetic clock."""
    m = monitor.Monitor(adc=Reader())
    rows = []
    for raw in lines:
        ms = 458 + len(m.adc.events) * 100
        at = f"2026-12-28T00:00:{ms//1000:02d}.{ms%1000:03d}+09:00"
        if row := m.usb(at, raw):
            rows.append(row)
    assert len(rows) == 10 and not m.issues, (len(rows), m.problem)
    assert all(d["paired"] for d in m.adc.events)
    assert rows[0]["j3_v"] == rows[1]["j3_v"]
    html = monitor.page(rows, m.adc)
    html = html.replace("저장 기록 · C-76", "모의 입력 · C-76").replace("RevA.3　·　읽기 전용", "PC 모의 시험")
    html = html.replace("</html>", """<script>
 $("demo").after($("adcPanel"));
 $("adcPanel").style.marginBottom="14px";
 jump(0)
</script>
</html>""")
    return html.replace("<main>", """<main>
<article id="demo"><div class="row"><h2>같은 평균, 다른 순간값</h2>
<button onclick="jump(0)">① J3 양 끝 도달</button><button onclick="jump(1)">② J3 일정</button>
<button onclick="jump(2)">③ J5·J6 끝값</button></div>
<p class="sub">①과 ② 모두 J3 평균은 2048이야. 아래 ADC 원시 범위에서 0과 4095 도달 횟수를 비교해 봐.
시각과 센서 입력은 모의 값이야. Wi-Fi와 자이로는 사용하지 않았어.</p></article>""")


def streams(core):
    off_host = core.parent / "off.c"
    off_host.write_text('#define TMR_ADC_QUALITY_ENABLED 0\n#include "' + str(HERE / "host.c") + '"\n')
    with adc_host(core, off_host) as off:
        reference, empty = run(off, "rails")
        assert not empty
        pending, _ = run(off, "pending_fault")
    with adc_host(core, HERE / "host.c") as exe:
        lines, data = run(exe, "rails")
        assert [s for s in lines if not s.startswith(TAGS)] == reference
        cur = read_current(lines)
        assert len(data) == len(cur) == 10 and cur[0]["pc0_counts"] == cur[1]["pc0_counts"] == "2048.00"
        assert data[0]["j3_low"] == data[0]["j3_high"] == 1 and data[1]["j3_min"] == 2048
        assert data[2]["j6_low"] == data[2]["j5_high"] == 200
        html = demo(lines)
        assert b"TEMP_AVG," in b"".join(reference)
        for i, d in enumerate(data, 1):
            assert d["seq"] == i and d["ms"] == 358+i*100 and not d["dropped"]
            assert d["ndtr_before"] == d["ndtr_after"] == 1400*(1+d["half"])
            assert d["vrefint_min"] == 1502 and d["j7_min"] == d["j8_min"] == 2
        backlog, _ = run(exe, "backlog")
        reader, keys = Reader(), []
        for raw in backlog:
            if m := K1.fullmatch(raw):
                keys.append(tuple(map(int, m.groups()[:2])))
            reader.feed("host", raw, 1, keys)
        assert keys == [(a["seq"], a["board_ms"]) for a in read_current(backlog)]
        assert len(keys) == 10 and [e["seq"] for e in reader.events] == [1, *range(4, 11)]
        assert all(e["paired"] for e in reader.events)
        assert reader.events[1]["skipped"] == 2 and reader.events[1]["unknown"] == 0
        failed_send, rejected = run(exe, "adcq_usb_fail")
        assert len(read_current(failed_send)) == 10
        assert [e["seq"] for e in rejected] == [1, *range(3, 11)]
        assert [e["dropped"] for e in rejected] == [0] + [1]*8
        after, _ = run(exe, "pending_fault")
        assert [s for s in after if not s.startswith(TAGS)] == pending
        _, fault = run(exe, "scan_fault")
        assert len(fault) == 2 and fault[0]["kind"] == "summary" and fault[0]["seq"] == 1
        assert fault[1]["reason"] == "block_changed" and fault[1]["seq"] == 2
        for case in ("normal", "both_high", "wrap", "seq_wrap", "multi", "estop", "uart_busy"):
            _, stats = run(exe, case)
            assert len(stats) == 12 and all(e["kind"] == "summary" for e in stats)
        for case, reason in [
                ("adc_start","adc_dma_start"), ("timer_start","tim2_start"),
                ("missed","missed_block"), ("wrong_half","missed_block"),
                ("no_block","block_timeout"), ("pending_fault","block_timeout"),
                ("irq_during_read","block_changed"), ("overwrite","block_changed"),
                ("stream_off","adc_or_dma_error"), ("overrun","adc_or_dma_error"),
                ("adc_error","adc_or_dma_error")]:
            _, events = run(exe, case)
            assert events[-1]["reason"] == reason and events[-1]["kind"] == "fault"
            assert all(d["kind"] == "summary" for d in events[:-1])
            fault = events[-1]
            if case == "pending_fault":
                assert len(events) == 1 and fault["dropped"] == 1
            if case in ("irq_during_read","overwrite","overrun"):
                assert len(events) == 1
            if case == "overrun":
                assert fault["ovr"] == 1
            if case == "stream_off":
                assert fault["dma_off"] == fault["dma_error"] == 1
            if case == "adc_error":
                assert fault["adc_error"] == 1
        return html


def main():
    if not __debug__:
        sys.exit("Run without -O")
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--installed", action="store_true", help="Require the saved files to match too")
    args.add_argument("--write-demo", action="store_true", help="Regenerate the PC simulation page")
    options = args.parse_args()
    files = render()
    if options.installed:
        different = False
        for name, text in files.items():
            actual = (CORE / "Src" / name).read_text()
            if actual != text:
                print("".join(difflib.unified_diff(text.splitlines(True), actual.splitlines(True),
                                                  "C-76/"+name, "disk/"+name)))
                different = True
        if different:
            sys.exit("Saved firmware differs from the C-76 guide")
    with TemporaryDirectory(prefix="tmr-c76-") as tmp:
        core = Path(tmp) / "Core"
        shutil.copytree(CORE, core)
        for name, code in files.items():
            (core / "Src" / name).write_text(code)
        for air in (0, 1):
            for diag in (0, 1):
                syntax(core, air, diag)
        html = streams(core)
    if options.write_demo:
        DEMO.write_text(html, encoding="utf-8")
    print("C-76 PC PASS: six replacements, four mode combinations, paired output and failure cases")


if __name__ == "__main__":
    main()
