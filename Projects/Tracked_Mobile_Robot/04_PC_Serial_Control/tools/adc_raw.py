"""C-78. Verify one ordered ADC snapshot in a saved ST-LINK log. Offline only."""
import argparse
from binascii import crc_hqx
import csv
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
import re
from statistics import mean, pstdev
import struct

from adc_quality import PINS, SCANS, MASK, decode, number, require
from export_current_adc import FRAME
from export_sensor_link import K1

TARGET = 201
PER_PACKET = 5
PACKETS = SCANS // PER_PACKET
RANKS = len(PINS)
TAG = b"ADCR1,"
WORD = struct.Struct("<7H")
PAYLOAD = re.compile(rb"[0-9A-F]{105}")
SUMS = re.compile(rb"[0-9A-F]{35}")


@dataclass(frozen=True)
class Snapshot:
    seq: int
    ms: int
    block_id: int
    rows: tuple

    def binary(self):
        return b"".join(WORD.pack(*row) for row in self.rows)

    def statistics(self):
        for pin, series in zip(PINS, zip(*self.rows), strict=True):
            jumps = [abs(b-a) for a, b in zip(series, series[1:])]
            yield dict(pin=pin, low=min(series), high=max(series), zero=series.count(0),
                       full=series.count(4095), avg=mean(series), sd=round(pstdev(series), 5),
                       max_step=max(jumps), step_at=jumps.index(max(jumps))+1 if max(jumps) else None)


def packet(line):
    require(line.endswith(b"\r\n") and line.count(b"*") == 1, "ADCR1 framing")
    body, check = line[:-2].split(b"*")
    require(number(check, 4) == crc_hqx(body, 0xffff), "ADCR1 CRC")
    fields = body.split(b",")
    require(fields[0] == b"ADCR1" and len(fields) in (6, 7), "ADCR1 fields")
    seq, ms, part, block_id = (number(f, w) for f, w in zip(fields[1:5], (8, 8, 2, 8)))
    require(part < PACKETS and len(fields) == (7 if part == 0 else 6), "ADCR1 index")
    require(PAYLOAD.fullmatch(fields[5]), "ADCR1 data length or alphabet")
    sums = None
    if part == 0:
        require(SUMS.fullmatch(fields[6]), "ADCR1 sums")
        sums = [int(fields[6][i:i+5], 16) for i in range(0, 35, 5)]
    data = [int(fields[5][i:i+3], 16) for i in range(0, 105, 3)]
    return (seq, ms, block_id), part, sums, data


def verify(snapshot, sums, quality, current, voltage):
    """Independent replay of the rank reductions and the two USB unit conversions."""
    digest = 2166136261
    for row in snapshot.rows:
        for word in row:
            digest = ((digest ^ word) * 16777619) & MASK
    require(digest == snapshot.block_id, "ADCR1 block ID")
    for s, total, advertised in zip(snapshot.statistics(), map(sum, zip(*snapshot.rows)), sums, strict=True):
        pin = s["pin"]
        require(total == advertised, "sum " + pin)
        for key, suffix in (("low", "min"), ("high", "max"), ("zero", "low"), ("full", "high")):
            require(s[key] == quality[pin + "_" + suffix], "ADCQ1 " + pin + " " + suffix)
    counts = [(s*100 + SCANS//2)//SCANS for s in sums]
    left, right, ref, cal = current
    require([left, right, ref] == [counts[3], counts[4], counts[1]], "CURRENT_ADC mismatch")
    require(1 <= cal <= 4095 and ref > 0, "reference")
    uv = [round(Fraction(33 * cal * 727208 * counts[ch], 4095 * ref)) for ch in (0, 2)]
    require(uv == voltage, "K1 mismatch")


def read(source):
    """Require one run with all 40 consecutive CURRENT_ADC/K1/ADCQ1/ADCR1 groups."""
    key = quality = current = voltage = sums = None
    rows = []
    stage = 0
    for lineno, line in enumerate(source, 1):
        try:
            if len(rows) == SCANS:
                require(b"ADCR1" not in line, "more than one snapshot or trailing packet")
                continue
            if key is None:
                if b"ADCR1" in line:
                    raise ValueError("raw packet without start")
                m = FRAME.fullmatch(line)
                if not m or int(m[1]) != TARGET:
                    continue
                key = TARGET, int(m[2])
                require(key[1] <= MASK, "ms")
            if line.startswith((b"ENC_SELF_TEST", b"ADCF1", b"AIR48")):
                raise ValueError("restart, fault or drive mode")
            if not line.startswith((b"CURRENT_ADC", b"K1,", b"ADCQ1", b"ADCR1")):
                require(b"ADCR1" not in line, "corrupt raw packet")
                continue
            part = len(rows) // PER_PACKET
            expected = TARGET + part, (key[1] + 100 * part) & MASK
            if stage == 0:
                m = FRAME.fullmatch(line)
                require(m and tuple(map(int, m.groups()[:2])) == expected, "CURRENT_ADC order")
                if not part:
                    current = list(map(int, m.groups()[2:]))
            elif stage == 1:
                m = K1.fullmatch(line)
                require(m and tuple(map(int, m.groups()[:2])) == expected, "K1 order")
                if not part:
                    voltage = [int(m[3]), int(m[4])]
            elif stage == 2:
                q = decode(line)
                require(q["kind"] == "summary" and (q["seq"], q["ms"]) == expected, "ADCQ1 order")
                require(q["dropped"] == 0, "ADCQ1 dropped")
                if not part:
                    quality = q
            else:
                identity, index, totals, data = packet(line)
                require(part == index and identity[:2] == key, "ADCR1 order or key")
                if not part:
                    block_id, sums = identity[2], totals
                require(identity[2] == block_id, "ADCR1 mixed blocks")
                rows.extend(tuple(data[i:i+RANKS]) for i in range(0, len(data), RANKS))
            stage = (stage + 1) % 4
        except ValueError as exc:
            raise ValueError(f"line {lineno}: {exc}") from exc
    require(len(rows) == SCANS, f"incomplete ADCR1 ({len(rows)//PER_PACKET}/{PACKETS})")
    result = Snapshot(*key, block_id, tuple(rows))
    verify(result, sums, quality, current, voltage)
    return result


def page(snapshot, simulation=False):
    path = Path(__file__).with_suffix(".html")
    data = dict(seq=snapshot.seq, ms=snapshot.ms, rows=snapshot.rows, stats=list(snapshot.statistics()))
    label = "PC 모의 입력" if simulation else "저장한 USB 기록"
    return path.read_text(encoding="utf-8").replace("@SOURCE@", label).replace(
        "@DATA@", json.dumps(data, separators=(",", ":"), allow_nan=False))


def export(snapshot, folder):
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "scans.le16").write_bytes(snapshot.binary())
    with (folder / "scans.csv").open("w", newline="", encoding="utf-8") as out:
        w = csv.writer(out)
        w.writerow(["scan", "nominal_offset_us", *PINS])
        w.writerows([i, 500*i, *row] for i, row in enumerate(snapshot.rows))
    (folder / "review.html").write_text(page(snapshot), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="mixed raw.bin from one sensor-only run")
    parser.add_argument("output", type=Path, help="new directory, created only after verification")
    args = parser.parse_args()
    try:
        with args.log.open("rb") as log:
            snapshot = read(log)
        export(snapshot, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"C-78 seq={snapshot.seq} ms={snapshot.ms} {len(snapshot.binary())} B · {args.output}")
    for s in snapshot.statistics():
        print(s)


if __name__ == "__main__":
    main()
