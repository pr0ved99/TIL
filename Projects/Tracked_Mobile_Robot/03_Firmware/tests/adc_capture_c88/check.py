"""C-88. PC only, including the unmodified, drive-inhibited STM32 loop and mock HAL."""
import argparse
from binascii import crc32
import csv
from pathlib import Path
import re
from statistics import median
import subprocess
import sys

if not __debug__:
    raise SystemExit("Run without -O")
HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
LOGS = PROJECT / "assets/logs/pcb_design/2026-12-22_first_board"
OUT = LOGS / "drive_capture_c88"
sys.path[:0] = [str(HERE.parent), str(PROJECT / "04_PC_Serial_Control/tools"), str(LOGS)]
from test_sensor_link_bench import CORE, native_fixture
from monitor_c46 import Monitor, Reader
import adc_capture88 as reader
import adc_raw
from drive_transfer_c87 import verify as wire

CASES = ("normal", "stop", "early_stop", "no_end", "release", "encoder", "peer", "timeout_peer",
         "unpaired", "outage", "voltage", "usb_error", "pre_overwrite", "dma", "range", "bad_last")



def guide(core):
    """Check all 15 sections and reconstruct the modified files from the original lines."""
    doc = (HERE/"README.md").read_text()
    sections = re.split(r"^## \d+\. ", doc, flags=re.M)[1:]
    assert len(sections)==15
    edits, new = {}, []
    for section in sections:
        intro, rest = section.split("```c\n")
        assert re.findall(r"^\*\*(.+?)\*\*", intro, re.M)==["역할", "연결", "변경", "교체 범위"]
        code = rest.split("```", 1)[0]
        name, a, b = re.search(r"/Core/([\w/.]+)#L(\d+)-L(\d+)", intro).groups()
        source = (core/name).read_text().splitlines(True)
        assert "".join(source[int(a)-1:int(b)])==code
        if name == "Src/adc_capture88.inc":
            new.append(code)
        else:
            start, end = map(int, re.search(r"기준 (\d+)~(\d+)행",intro).groups())
            edits.setdefault(name,[]).append((start-1,end,code))
    assert "\n".join(new)==(core/"Src/adc_capture88.inc").read_text()
    for name, changes in edits.items():
        original = subprocess.check_output(["git","show","9a1e1aa2:./"+name],
                                           cwd=CORE,text=True).splitlines(True)
        for start,end,code in sorted(changes, reverse=True):
            original[start:end]=[code]
        assert "".join(original)==(core/name).read_text(), name


def syntax(core):
    flags = ["cc", "-std=gnu11", "-Wall", "-Werror", "-fsyntax-only",
             "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", core/"Inc"]
    for folder in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                   "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        flags += ["-isystem", core.parent/"Drivers"/folder]
    for opt, raw, quality, air in ((1,1,1,0), (0,1,1,0), (1,0,1,0), (1,0,0,0),
                                   (1,1,1,1), (1,0,0,1), (2,1,1,0), (0,0,0,1)):
        opts = [f"-DTMR_ADC_CAPTURE88_ENABLED={opt}", f"-DTMR_ADC_RAW_ENABLED={raw}",
                f"-DTMR_ADC_QUALITY_ENABLED={quality}", f"-DTMR_AIR48_ENABLED={air}"]
        test = subprocess.run([*flags, *opts, core/"Src/main.c", core/"Src/uart_mvp_protocol.c"],
                              capture_output=True, text=True, timeout=15)
        if opt and (not raw or air or opt != 1):
            assert test.returncode and "C-88 requires" in test.stderr, test.stderr
        else:
            assert test.returncode == 0, test.stderr


def build(core, root, on, bench=False):
    exe = root / ("bench88" if bench else f"sensor88_{on}")
    opts = ["-O2"] if bench else ["-O1", "-fsanitize=undefined", "-fno-sanitize-recover=all"]
    subprocess.run(["cc", "-std=c11", "-Wall", "-Werror", *opts, "-I", root,
                    "-I", HERE.parent, "-I", HERE.parent/"k1_voltage_c24", "-I", core/"Src",
                    "-DTMR_ADC_QUALITY_ENABLED=1", "-DTMR_ADC_RAW_ENABLED=1",
                    f"-DTMR_ADC_CAPTURE88_ENABLED={on}", HERE/"host.c", core/"Src/k1_voltage.c",
                    "-o", exe], check=True, timeout=25)
    return exe


def run(exe, case):
    proc = subprocess.run([exe, case], capture_output=True, timeout=10)
    assert proc.returncode == 0, (case, proc.stderr[-500:])
    lines = proc.stdout.splitlines(True)
    extras = [x for x in lines if x.startswith(reader.TAGS)]
    old = [x for x in lines if not x.startswith(reader.TAGS)]
    stamps = [int(t) for t in re.findall(rb"PACKET (\d+) ", proc.stderr)]
    assert len(stamps) == len(extras) and all(y-x >= 100 for x,y in zip(stamps,stamps[1:]))
    assert all(t%100 < 80 and t >= 31300 for t in stamps)
    metrics = tuple(map(int, re.search(rb"SUMMARY (.*)", proc.stderr)[1].split()))
    return lines, old, extras, metrics, stamps, proc.stderr


def reject(lines, reason):
    try:
        reader.read(lines)
    except ValueError:
        return
    raise AssertionError("accepted " + reason)


def expected():
    def row(seq, i):
        j = seq*200+i
        return (j%5, 1506+j%5, (j+2)%6, *((j*(ch+1)+seq+ch)%4096 for ch in range(3,7)))
    with (LOGS / "drive_capture_c86/indices.csv").open() as fh:
        schedule = [int(r["scan"]) for r in csv.DictReader(fh)]
    assert schedule == wire.capture.schedules()["pairs"]
    return [row(251,i) for i in range(200)] + [row(264+j//200,j%200) for j in schedule] + [
        row(313,i) for i in range(200)]


def validate(lines, extra):
    assert len(extra) == 121 and len(adc_raw.read(lines).rows) == 200
    m = Monitor(adc=Reader())
    for raw in lines:
        m.usb("2026-12-28T00:00:00.000+09:00", raw)
    assert not m.issues and len(m.adc.events)==460 and all(e["paired"] for e in m.adc.events), m.problem
    record = reader.read(lines)
    rows = expected()
    assert [r[4:] for r in record.samples] == rows and len(record.binary())==8400
    assert record.peaks_us == (0,0,0)  # The native mock freezes SysTick within each poll.
    key = (0x5a0671b2, 0x87654321, 125, "S")
    anchors = [(seq, 275 + seq*100) for seq in (251,264,313)]
    codes = [v for row in rows for v in row]
    assert record.key == (*key[:3], crc32(record.binary()))
    assert list(wire.encode(key, anchors, codes)) == extra[:-1]
    assert wire.decode(extra[:-1], key, anchors) == ("complete", record.binary())
    # Corrupt complete frames without changing arbitrary sensor lines.
    sensor = [x for x in lines if not x.startswith(reader.TAGS)]
    bad = 0
    for name, frames, _ in wire.damaged(extra[:-1]):
        if name == "crc16":  # C-87's fixture changes a specific marker.
            frames = [extra[0][:-8]+b"!"+extra[0][-7:]] + extra[1:-1]
        reject(sensor+frames+extra[-1:], name)
        bad += 1
    reject([x for x in lines if x!=extra[-1]], "no end")
    reject(sensor + extra + extra[-1:], "duplicate end")
    reject(sensor + extra[:-1] + [wire.frame(["DSTAT1"]+["0"*8]*7)], "wrong end")
    reject([x for x in lines if not x.startswith(b"ADCQ1,00000114,")], "missing summary")
    assert bad == 16


def verify(core):
    guide(core)
    syntax(core)
    rows = []
    with native_fixture(core,"cc") as fixture:
        off, on = [build(core, fixture.parent, opt) for opt in (0,1)]
        for case in CASES:
            _, ref, empty, ref_metrics, _, _ = run(off, case)
            lines, legacy, extra, stats, stamps, stderr = run(on, case)
            assert not empty and legacy == ref and stats == ref_metrics, case
            ram, count, sent, state = map(int, re.search(rb"C88 (.*)",stderr)[1].split())
            assert sent == len(extra) and ram <= 8600
            if case=="normal":
                assert state==4 and count==4200 and stats==(460,18,1,5,0,0,460,0)
                validate(lines, extra)
            else:
                assert state==5 and (sent == 120 if case=="no_end" else sent < 120)
                assert bool(sent) == (case in {"stop","no_end","release","encoder","peer","timeout_peer",
                                                "outage","voltage","usb_error"}), case
                reject(lines,case)
            rows.append(dict(case=case, same_legacy=legacy==ref, blocks=stats[6], current=stats[0],
                             max_age_ms=stats[1], loop_ms=stats[2], enc_ms=stats[3],
                             usb_errors=stats[4], dropped=stats[5], ack_ms=stats[7] or "",
                             data_frames=sum(x.startswith(b"DRAW1,") for x in extra),
                             end_frames=sum(x.startswith(b"DSTAT1,") for x in extra),
                             first_ms=stamps[0] if stamps else "", last_ms=stamps[-1] if stamps else "",
                             storage_B=ram))
        bench = build(core, fixture.parent, 1, True)
        times = [list(map(int, re.search(rb"HOST_NS (.*?) check",run(bench,"bench")[-1])[1].split()))
                 for _ in range(5)]
        print("PC only, median ns/call (-O2)", *(median(t) for t in zip(*times)))
    return wire.capture.table(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, default=CORE)
    parser.add_argument("--write", action="store_true")
    opt = parser.parse_args()
    csv_file = OUT/"cases.csv"
    data = verify(opt.core.resolve()).encode()
    if opt.write:
        csv_file.write_bytes(data)
    assert csv_file.read_bytes() == data
    print("C-88 PC PASS · 8 configs · 16 ON/OFF pairs · 4200 words · 20 rejected streams")


if __name__ == "__main__":
    main()
