"""C-87 offline only. Compare native control traces, mock a deferred stream, and replay C-68."""
import argparse
from binascii import crc32
from hashlib import sha256
from pathlib import Path
import re
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

if not __debug__:
    raise SystemExit("Run without -O")
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
TESTS = HERE.parents[4] / "03_Firmware/tests/adc_deferred_c87"
sys.path.insert(0, str(BASE))
from drive_capture_c86 import verify as capture
from monitor_c46 import Reader, replay
from adc_budget_c75.verify import frame, intact

SIZE, COUNT = 179, 120
FIELDS = ("side fault mode reason phase submitted received event_done_ms first_ms last_ms "
          "current k1 enc gyro max_age_ms max_gap_ms usb_errors closed").split()


def native():
    proc = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-s", "-p",
                           "no:cacheprovider", "--tb=short", str(TESTS)],
                          cwd=TESTS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=120, text=True)
    if proc.returncode:
        raise RuntimeError(proc.stdout[-2500:])
    records = {}
    for line in proc.stdout.splitlines():
        if "C87 " not in line:
            continue
        items = line.split("C87 ", 1)[1].split()
        key = tuple(items[:3])
        record = dict(zip(FIELDS, items, strict=True))
        assert records.setdefault(key, record) == record
    assert len(records) == 27 and "24 passed" in proc.stdout
    assert f"PART_BYTES = {SIZE}, PARTS = {COUNT}" in (TESTS / "drain.inc").read_text()
    return capture.table([records[key] for key in sorted(records)])


def synthetic():
    """Use unique ranks and include the ADCF1 substring collision as a negative control."""
    def scans(phase, count):
        return [tuple((i*(j+1)+j+phase*1000) % 4096 for j in range(7)) for i in range(count)]
    before, running, after = scans(0, 200), scans(1, 4400), scans(2, 200)
    before[0] = (0xadc, 0xf10, *before[0][2:])
    rows = before + [running[i] for i in capture.schedules()["pairs"]] + after
    return [v for row in rows for v in row]


def encode(key, anchors, words):
    """Proposal for costing. No C-78 packet is reused or relabelled."""
    stm, esp, base, side = key
    group = crc32(pack("<4200H", *words))
    for i in range(COUNT):
        window, part = divmod(i, 40)
        seq, ms = anchors[window]
        data = "".join(f"{n:03x}" for n in words[i*35:(i+1)*35])
        fields = ["DRAW1", f"{stm:08x}", f"{esp:08x}", f"{base:08x}", side, str(window),
                  f"{seq:08x}", f"{ms:08x}", f"{part:02x}", f"{group:08x}", data]
        packet = frame(fields)
        assert len(packet) == SIZE
        yield packet


def decode(packets, key, anchors):
    """One bounded trial. Errors discard the entire synthetic acquisition."""
    if any(line.startswith(b"ENC_SELF_TEST,") for line in packets):
        return "restart", None
    if len(packets) != COUNT:
        return "incomplete", None
    codes = []
    group = None
    for i, line in enumerate(packets):
        if len(line) != SIZE or not intact(line):
            return "frame", None
        fields = line.partition(b"*")[0].split(b",")
        if len(fields) != 11 or fields[0] != b"DRAW1":
            return "tag", None
        _, stm, esp, base, side, window, seq, ms, part, checksum, payload = fields
        if not all(re.fullmatch(rb"[0-9a-f]{8}", x) for x in (stm, esp, base, seq, ms, checksum)):
            return "fields", None
        if (int(stm, 16), int(esp, 16), int(base, 16), side) != (*key[:3], key[3].encode()):
            return "trial", None
        slot, n = divmod(i, 40)
        if window != str(slot).encode() or part != f"{n:02x}".encode():
            return "order", None
        if (int(seq, 16), int(ms, 16)) != anchors[slot]:
            return "capture_time", None
        if i == 0:
            group = checksum
        if checksum != group or not re.fullmatch(rb"[0-9a-f]{105}", payload):
            return "group", None
        codes.extend(int(payload[j:j+3], 16) for j in range(0, 105, 3))
    data = pack("<4200H", *codes)
    if crc32(data) != int(group, 16):
        return "payload", None
    return "complete", data


def damaged(lines):
    def change(idx, field, replacement):
        result = lines.copy()
        values = result[idx].partition(b"*")[0].decode().split(",")
        values[field] = replacement
        result[idx] = frame(values)
        assert intact(result[idx])
        return result
    yield "middle_lost", lines[:55]+lines[56:], "incomplete"
    yield "cut", lines[:25], "incomplete"
    yield "missing_last", lines[:-1], "incomplete"
    yield "duplicate", lines[:51]+lines[50:51]+lines[52:], "order"
    yield "order", lines[:39]+[lines[40], lines[39]]+lines[41:], "order"
    yield "truncated", lines[:-1]+[lines[-1][:-7]], "frame"
    yield "boot_boundary", lines[:42]+[b"ENC_SELF_TEST,OK\r\n"]+lines[42:], "restart"
    yield "crc16", [lines[0].replace(b"adcf10", b"adcf11")]+lines[1:], "frame"
    for field, name in enumerate(("stm_boot", "esp_boot", "other_run"), 1):
        yield name, change(75, field, "00000001"), "trial"
    yield "direction", change(61, 4, "L"), "trial"
    yield "sequence", change(1, 6, "00000002"), "capture_time"
    yield "tx_as_capture", change(70, 7, "00021c5e"), "capture_time"
    yield "mixed", change(9, 9, "00000000"), "group"
    yield "recomputed_line_crc", change(6, 10, "a"*105), "payload"


def inject(usb, packets, positions):
    """Replay at the original PC timestamps. This stage tests parsing, not UART delay."""
    original = (usb / "raw.bin").read_bytes().split(b"\n")
    times = (usb / "rx.time").read_text().splitlines()
    assert len(original) == len(times)-1 and original[-1].endswith(b",gyro")
    marked = {pos: part for pos, part in zip(positions, packets, strict=True)}
    assert len(marked) == len(packets)
    wire = bytearray()
    stamps = [times[0]]
    observed = []
    for raw, stamp in zip(original[:-1], times[1:-1], strict=True):
        at = stamp.split()[0]
        wire.extend(raw+b"\n")
        stamps.append(f"{at} {len(stamps)}")
        if at in marked and raw.startswith(b"K1,"):
            packet = marked.pop(at)
            wire.extend(packet)
            stamps.append(f"{at} {len(stamps)}")
            observed.append(packet)
    assert not marked and observed == packets
    wire.extend(original[-1])
    stamps.append(times[-1])
    with TemporaryDirectory(prefix="tmr-c87-") as temp:
        folder = Path(temp)
        (folder / "raw.bin").write_bytes(wire)
        (folder / "rx.time").write_text("\n".join(stamps)+"\n")
        (folder / "status.jsonl").write_bytes((usb / "status.jsonl").read_bytes())
        adc = Reader()
        rows, monitor = replay(folder, adc=adc)
        assert not adc.events
        received = []
        for line in (folder / "raw.bin").read_bytes().splitlines(keepends=True):
            if line.startswith(b"DRAW1,"):
                received.append(line)
            elif received and len(received) < COUNT and line.startswith(b"ENC_SELF_TEST,"):
                received.append(line)
        assert received == packets
        return rows, monitor, received


def check_replay():
    trial = capture.drive.TRIALS[-1]
    assert trial[0] == "C-68"
    folder = BASE / trial[1]
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        assert sha256((folder / name).read_bytes()).hexdigest() == digest
    usb = folder / "usb"
    info = capture.analyze(*trial)
    rows, monitor = replay(usb, adc=Reader())
    assert not monitor.adc.events and len(rows) == 2481
    assert monitor.issues == 2 and monitor.problem == "trailing partial USB record"
    assert info["stop"] == "done" and info["same_esp_at_low"] and info["low_span_ms"] == 14100
    blocks = {r["seq"]:r for r in rows if r["boot"] == 2}
    low = [r for r in blocks.values() if r["ms"] > info["on_ms"] and r["k1"] == "BOTH_LOW"]
    key = info["stm_id"], low[0]["esp_boot"], info["base"], info["side"]
    assert key == (2167696903, 3439039846, 797544955, "R")
    anchors = [(seq, blocks[seq]["ms"]) for seq in
               (info["pre_seq"], info["first_seq"], info["post_seq"])]
    words = synthetic()
    packets = list(encode(key, anchors, words))
    # Uppercase hexadecimal ADCF1 inside a sample would be mistaken for a bad
    # ADC diagnostic by the existing reader. Require a disjoint alphabet.
    collision = Reader()
    collision.feed("", packets[0].upper(), 2, [])
    assert len(collision.events) == 1 and collision.events[0]["kind"] == "invalid"
    results = []
    for name, lines, skip in (("paced", packets, 0), ("lag900", packets, 9),
                              ("cut", packets[:25], 0), ("middle_lost", packets[:55]+packets[56:], 0)):
        offsets = [i + (skip if i >= 20 else 0) + int(name == "middle_lost" and i >= 55)
                   for i in range(len(lines))]
        assert offsets[-1]*100 <= info["low_span_ms"]
        modified, audit, raw = inject(usb, lines, [low[i]["pc_time"] for i in offsets])
        assert modified == rows and audit.air_end == monitor.air_end and audit.gyro_records == monitor.gyro_records
        assert (audit.issues, audit.problem) == (monitor.issues, monitor.problem)
        state, payload = decode(raw, key, anchors)
        if len(lines) == COUNT:
            assert state == "complete" and payload == pack("<4200H", *words)
        else:
            assert state == "incomplete" and payload is None
        results.append(dict(scenario=name, packets=len(raw), extra_B=sum(map(len, raw)),
                            span_ms=100*offsets[-1], same_rows=len(rows), same_issues=audit.issues,
                            air_result=audit.air_end["air_reason"], synthetic=state))
    bad = list(damaged(packets))
    for name, lines, expected in bad:
        assert decode(lines, key, anchors) == (expected, None), name
    assert len(bad) == 16
    return capture.table(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    outputs = {"replay.csv": check_replay(), "native.csv": native()}
    for name, text in outputs.items():
        if args.write:
            (HERE / name).write_text(text)
        assert (HERE / name).read_bytes() == text.encode(), name
    print("C-87 OK · native 24 · PC replay 4 × 2481 · rejected streams 16")


if __name__ == "__main__":
    main()
