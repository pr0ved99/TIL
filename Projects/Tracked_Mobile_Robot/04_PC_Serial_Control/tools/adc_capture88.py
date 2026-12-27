"""C-88. Read a single drive-inhibited SENSOR run from an offline ST-LINK log."""
import argparse
from binascii import crc32, crc_hqx
import csv
from dataclasses import dataclass
from pathlib import Path
import re
import struct

from adc_quality import MASK, PINS, SCANS, decode, require
from export_sensor_link import K1

STAGES = (251, 264, 313)
PARTS = 40
TAGS = (b"DRAW1,", b"DSTAT1,")
HEX = re.compile(rb"[a-f0-9]{8}")


@dataclass(frozen=True)
class Record:
    key: tuple
    peaks_us: tuple
    samples: tuple

    def binary(self):
        return b"".join(struct.pack("<7H", *row[4:]) for row in self.samples)


def fields(raw, count, size):
    body, sep, check = raw.partition(b"*")
    require(len(raw) == size and sep and check == f"{crc_hqx(body, 65535):04X}\r\n".encode(),
            "packet length or CRC16")
    f = body.split(b",")
    require(len(f) == count, "field count")
    return f


def ids(values):
    require(all(HEX.fullmatch(s) for s in values), "hex field")
    return tuple(int(s, 16) for s in values)


def read(source):
    """Keep DMA block numbers and times. The middle window is not continuous."""
    quality = {}
    rails = {}
    key = peaks = None
    rows = []
    part = 0
    for raw in source:
        if peaks is not None:
            require(not raw.startswith(TAGS), "second capture")
            continue
        if raw.startswith((b"ENC_SELF_TEST,", b"ADCF1,", b"AIR48,")):
            require(not quality and not part and raw.startswith(b"ENC_SELF_TEST,"), "restart or fault")
        if raw.startswith(b"K1,"):
            m = K1.fullmatch(raw)
            if m and STAGES[0] <= int(m[1]) <= STAGES[-1]:
                require(m[5] == b"BOTH_LOW" and int(m[1]) not in rails, "rails")
                rails[int(m[1])] = int(m[2])
        if raw.startswith(b"ADCQ1,"):
            q = decode(raw)
            seq = q["seq"]
            if STAGES[0] <= seq <= STAGES[-1]:
                require(seq == STAGES[0] + len(quality) and not q["dropped"], "missing ADC block")
                require(rails.get(seq) == q["ms"], "K1 time")
                if quality:
                    require(q["ms"] == (quality[seq-1]["ms"] + 100) & MASK, "ADC time")
                quality[seq] = q
        if not raw.startswith(TAGS):
            continue
        require(STAGES[-1] in quality, "missing acquisition window")
        if raw.startswith(TAGS[1]):
            values = ids(fields(raw, 8, 76)[1:])
            require(part == 120 and values[:4] == key, "unmatched timing report")
            peaks = values[4:]
            continue
        f = fields(raw, 11, 179)
        session = ids([*f[1:4], f[9]])
        if key is None:
            key = session
        slot, index = divmod(part, PARTS)
        require(part < 120 and session == key and all(key[:3]) and f[4] == b"S", "not one SENSOR capture")
        require(f[5] == str(slot).encode() and f[8] == f"{index:02x}".encode(), "packet order")
        base = STAGES[slot]
        require(ids(f[6:8]) == (base, quality[base]["ms"]), "anchor")
        require(re.fullmatch(rb"[a-f0-9]{105}", f[10]), "12-bit payload")
        for j in range(5):
            position = index*5 + j
            scan = (2*((position//2)*4421//200) + position%2) if slot == 1 else position
            seq = base + scan//SCANS
            values = tuple(int(f[10][i:i+3], 16) for i in range(j*21, j*21+21, 3))
            q = quality[seq]
            for pin, v in zip(PINS, values, strict=True):
                require(q[pin+"_min"] <= v <= q[pin+"_max"], "outside ADC range")
            rows.append((slot, seq, q["ms"], scan%SCANS, *values))
        part += 1

    require(peaks is not None and len(rows) == 600, f"incomplete capture ({part}/120)")
    result = Record(key, peaks, tuple(rows))
    require(crc32(result.binary()) == key[3], "group CRC32")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--csv", type=Path, help="create a new CSV, never overwrite a log")
    opts = parser.parse_args()
    try:
        with opts.log.open("rb") as stream:
            data = read(stream)
    except ValueError as error:
        parser.error(str(error))
    if opts.csv:
        with opts.csv.open("x", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(("window", "seq", "block_end_ms", "scan_in_block", *PINS))
            writer.writerows(data.samples)
    print("C-88 SENSOR · 3 × 200 scans · CRC32 %08x" % data.key[3])
    print("peak us (copy / CRC slice / format)", *data.peaks_us)


if __name__ == "__main__":
    main()
