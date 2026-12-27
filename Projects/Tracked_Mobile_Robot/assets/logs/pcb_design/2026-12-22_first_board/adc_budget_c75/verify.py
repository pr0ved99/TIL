"""C-75 offline capacity study. Never opens a port or builds a target."""
from binascii import crc_hqx
from collections import deque
import csv
import gzip
from io import StringIO
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

if not __debug__:
    raise SystemExit("Use Python without -O")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from sensor_quality_c74.verify import CAPTURES, checked
from export_sensor_link import DIAG, KEYS, K1, SENSOR
from monitor_c46 import Monitor, pc_ms, replay

STM = HERE.parents[4] / "03_Firmware/stm32_uart_mvp"
ORDER = ("J7", "VREFINT", "J8", "J3", "J4", "J5", "J6")
SCANS = 200
SAMPLES = SCANS * len(ORDER)
FREQ, CPU, BPS = 2000, 84_000_000, 11_520  # scans/s, CPU Hz, USART2 payload bytes/s
HZ = FREQ // SCANS
ERRORS = ("adc_dma_start", "tim2_start", "adc_or_dma_error",
          "block_timeout", "missed_block", "block_changed")


def settings():
    def read(name):
        return (STM / "Core/Src" / name).read_text()

    ioc = (STM / "stm32_uart_mvp.ioc").read_text().splitlines()
    assert f"RCC.HCLKFreq_Value={CPU}" in ioc and "RCC.APB1TimFreq_Value=84000000" in ioc
    t, adc, uart, main = map(read, ("tim.c", "adc.c", "usart.c", "main.c"))
    assert "htim2.Init.Prescaler = 83;" in t and "htim2.Init.Period = 499;" in t
    assert "TIM_TRGO_UPDATE" in t and 84_000_000 == FREQ * 84 * 500
    assert all(k in adc for k in ("ADC_RESOLUTION_12B", "ADC_EXTERNALTRIGCONV_T2_TRGO",
                                  "NbrOfConversion = 7;", "DMA_CIRCULAR", "DMA_MDATAALIGN_HALFWORD"))
    assert re.findall(r"sConfig.Channel = ADC_CHANNEL_(\w+);", adc) == [
        "4", "VREFINT", "8", "10", "11", "12", "13"]
    assert re.findall(r"sConfig.Rank = (\d+);", adc) == list("1234567")
    assert f"ADC_BENCH_SCANS_PER_HALF = {SCANS}U" in main and "USB_BLOCKS = 4" in main
    for field in (f"BaudRate = {10 * BPS}", "WordLength = UART_WORDLENGTH_8B",
                  "StopBits = UART_STOPBITS_1", "Parity = UART_PARITY_NONE"):
        assert "huart2.Init." + field + ";" in uart
    assert set(re.findall(r'k1_stop_sampling\([^\n]*"(\w+)"', read("k1_runtime.inc"))) == set(ERRORS)


def frame(fields):
    body = ",".join(fields).encode("ascii")
    return body + f"*{crc_hqx(body, 0xffff):04X}\r\n".encode("ascii")


def intact(line):
    body, sep, check = line.partition(b"*")
    return bool(sep and check == f"{crc_hqx(body, 0xffff):04X}\r\n".encode("ascii"))


def summary(rows):
    assert len(rows) in (SCANS, FREQ)
    width = 2 if len(rows) == SCANS else 3
    assert all(len(r) == len(ORDER) and all(0 <= v <= 4095 for v in r) for r in rows)
    groups = []
    for col in zip(*rows, strict=True):
        groups.append(f"{min(col):03X}{max(col):03X}{col.count(0):0{width}X}{col.count(4095):0{width}X}")
    # Illustrative metadata. ADCW1 only models the size of a 1 s alternative.
    head = ["ADCQ1" if width == 2 else "ADCW1", "00000001" if width == 2 else "0000000A",
            "000001CA" if width == 2 else "0000054E", "0" if width == 2 else "1",
            f"{len(rows):0{width}X}", "578" if width == 2 else "AF0",
            "571" if width == 2 else "AE9", "00000000"]
    return frame(head + groups)


def examples():
    base = [2, 1502, 2, 2048, 2048, 2050, 2050]
    steady = [base.copy() for _ in range(SCANS)]
    mixed = [row.copy() for row in steady]
    for i, v in enumerate((0, 4095, 2049)):
        mixed[i][3] = v
    assert list(map(sum, zip(*steady))) == list(map(sum, zip(*mixed)))
    normal, hit, slow = summary(steady), summary(mixed), summary(mixed * HZ)
    assert b",8008000000," in normal and b",000FFF0101," in hit and b",000FFF00A00A," in slow
    extremes = summary([[0, 1502, 4095, *base[3:]]] * SCANS)
    assert b",000000C800," in extremes and b",FFFFFF00C8," in extremes
    faults = [frame(["ADCF1", "00000002", "0000022E", "1", "00000001", reason,
                     "AF0", "00000000", "00000000", "00", "00000000"]) for reason in ERRORS]
    assert len(normal) == len(hit) == len(extremes) == 129 and len(slow) == 144
    assert crc_hqx(b"123456789", 0xffff) == 0x29B1
    assert not intact(hit[:-1]) and not intact(hit.replace(b"0101", b"0102", 1))
    monitor = Monitor()
    for raw in (normal, hit, extremes, *faults):
        assert intact(raw) and len(raw) < 256
        assert monitor.usb("2026-12-28T00:00:00+09:00", raw) is None
    assert monitor.issues == 0 and monitor.pending is None
    return hit, len(slow), max(map(len, faults))


def peaks(folder):
    # Count every byte, including broken and trailing lines, in (t - window, t].
    queues = (deque(), deque())
    totals, high = [0, 0], [0, 0]
    last = count = 0
    with gzip.open(folder / "reads.time.gz", "rt") as f:
        for line in f:
            stamp, size = line.split()
            t, n = pc_ms(stamp), int(size)
            assert t >= last and n > 0
            last = t
            count += n
            for i, window in enumerate((100, 1000)):
                q = queues[i]
                while q and q[0][0] <= t - window:
                    totals[i] -= q.popleft()[1]
                q.append((t, n))
                totals[i] += n
                high[i] = max(high[i], totals[i])
    assert count == (folder / "raw.bin").stat().st_size
    return count, high


def compatibility(folder, lines, timings, sample):
    """Inject synthetic frames in a temporary copy, preserving timestamps and broken lines."""
    records = bytearray()
    times = [timings[0]]
    inserted = 0
    for raw, timing in zip(lines, timings[1:-1], strict=True):
        records.extend(raw)
        at = timing.split()[0]
        times.append(f"{at} {len(times)}")
        if match := K1.fullmatch(raw):
            seq, ms = int(match[1]), int(match[2])
            half = (seq - 1) & 1
            groups = sample.partition(b"*")[0].decode().split(",")[8:]
            injected = frame(["ADCQ1", f"{seq:08X}", f"{ms:08X}", str(half), "C8",
                              "AF0" if half else "578", "AE9" if half else "571", "00000000", *groups])
            assert len(injected) == len(sample)
            records.extend(injected)
            times.append(f"{at} {len(times)}")
            inserted += 1
    records.extend((folder / "raw.bin").read_bytes().rsplit(b"\n", 1)[1])
    with TemporaryDirectory() as tmp:
        test = Path(tmp)
        (test / "raw.bin").write_bytes(records)
        (test / "rx.time").write_text("\n".join([*times, timings[-1]]) + "\n")
        (test / "status.jsonl").write_bytes((folder / "status.jsonl").read_bytes())
        rows, monitor = replay(folder)
        after, other = replay(test)
        assert rows == after and vars(monitor) == vars(other)
    return inserted, len(rows), monitor.issues


def traffic(trial, folder, sample):
    lines, _ = checked(folder)
    timings = (folder / "rx.time").read_text().splitlines()
    elapsed = pc_ms(timings[-1].split()[1]) - pc_ms(timings[0].split()[1])
    extra = len(sample)
    injected, paired, issues = compatibility(folder, lines, timings, sample)
    count, (short, second) = peaks(folder)
    gaps = [tuple(int(s.split(b"=")[1]) for s in raw.split(b",")[1:3])
            for raw in lines if SENSOR.fullmatch(raw)]
    diag = [dict(zip(KEYS, map(int, m.groups()), strict=True))
            for raw in lines if (m := DIAG.fullmatch(raw))]
    assert gaps and diag and max(d["lost"] for d in diag) == 0
    return dict(trial=trial, duration_ms=elapsed, raw_bytes=count, mean_Bps=f"{1000*count/elapsed:.2f}",
                peak_100ms_B=short, peak_1s_B=second, plus_one_B=short + extra,
                plus_ten_B=second + extra*HZ, links=len(gaps), diagnostics=len(diag),
                q_seen_max=max(d["q"] for d in diag), poll_seen_ms=max(a for a, b in gaps),
                enc_seen_ms=max(b for a, b in gaps), injected=injected, same_rows=paired, same_issues=issues)


def cpu_cases(size):
    # Hypotheses only. Include setup/format/CRC separately from per-sample and IRQ work.
    for sample, pack, irq in ((10, 5000, 100), (20, 10000, 200),
                              (40, 20000, 300), (80, 40000, 600)):
        scan = SAMPLES * sample
        interrupts = (size + 1) * irq
        yield dict(cycles_per_value=sample, cycles_per_frame=pack, cycles_per_irq=irq,
                   extra_scan_us=f"{scan * 1e6/CPU:.2f}", pack_us=f"{pack * 1e6/CPU:.2f}",
                   irq_total_us=f"{interrupts * 1e6/CPU:.2f}",
                   extra_cpu_pct=f"{(scan + pack + interrupts) * HZ * 100/CPU:.3f}")


def output(name, rows):
    f = StringIO()
    writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = f.getvalue().encode()
    if sys.argv[1:]:
        (HERE / name).write_bytes(data)
    assert (HERE / name).read_bytes() == data
    print(data.decode(), end="")


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--write"])
    settings()
    demo, slow, fault = examples()
    size = len(demo)
    observed = [traffic(tag, HERE.parent / path, demo) for tag, path in CAPTURES.items()]
    assert sum(r["injected"] for r in observed) == sum(r["same_rows"] for r in observed) == 17039
    assert sum(r["links"] for r in observed) == 17035
    assert sum(r["diagnostics"] for r in observed) == 1702
    short = max(r["peak_100ms_B"] for r in observed)
    second = max(r["peak_1s_B"] for r in observed)
    assert short + 2*size < BPS // HZ and second + (HZ + 1)*size < BPS
    print(f"raw16={2*SAMPLES*HZ} raw12={SAMPLES*HZ*12//8} B/s, ADCQ1={size} ADCW1={slow} ADCF1<={fault} B")
    print(demo.decode().strip())
    output("traffic.csv", observed)
    output("cpu.csv", list(cpu_cases(size)))
