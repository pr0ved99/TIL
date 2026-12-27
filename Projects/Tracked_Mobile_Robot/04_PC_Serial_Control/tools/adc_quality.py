"""C-76. Decode independent STM32 USB diagnostics without modifying the sensor stream."""
from binascii import crc_hqx
import csv
import re

PINS = ("j7", "vrefint", "j8", "j3", "j4", "j5", "j6")
SCANS = 200
HALF = SCANS * len(PINS)
MASK = 0xFFFFFFFF
REASONS = (b"adc_dma_start", b"tim2_start", b"adc_or_dma_error",
           b"block_timeout", b"missed_block", b"block_changed")
TAGS = (b"ADCQ1", b"ADCF1")
FIELDS = ("pc_time line boot kind seq ms half scans ndtr_before ndtr_after dropped "
          "paired irq_delta_ms timing missing skipped unknown reason last_seq ndtr "
          "adc_error dma_error flags ovr dma_off").split()
FIELDS += [f"{pin}_{name}" for pin in PINS for name in ("min", "max", "low", "high")]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(raw, width):
    require(len(raw) == width and re.fullmatch(rb"[0-9A-F]+", raw), "format")
    return int(raw, 16)


def decode(raw):
    """Validate framing before trusting even a block number. No text repair."""
    require(raw.endswith(b"\r\n") and raw.count(b"*") == 1, "framing")
    body, checksum = raw[:-2].split(b"*")
    require(number(checksum, 4) == crc_hqx(body, 0xffff), "crc")
    f = body.split(b",")
    require(f[0] in TAGS and len(f) == (15 if f[0] == TAGS[0] else 11), "format")
    seq, ms, half = number(f[1], 8), number(f[2], 8), number(f[3], 1)
    if f[0] == b"ADCF1":
        # Fault evidence may describe an unexpected half or NDTR. Never infer samples.
        last, ndtr, flags = number(f[4], 8), number(f[6], 3), number(f[9], 2)
        require(half in (0, 1, 15) and f[5] in REASONS and flags <= 7, "fault_fields")
        return dict(kind="fault", seq=seq, ms=ms, half=None if half == 15 else half,
                    last_seq=last, reason=f[5].decode("ascii"), ndtr=None if ndtr == 4095 else ndtr,
                    adc_error=number(f[7], 8), dma_error=number(f[8], 8), flags=flags,
                    ovr=None if flags & 4 else flags & 1, dma_off=None if flags & 4 else (flags >> 1) & 1,
                    dropped=number(f[10], 8))

    scans, before, after = number(f[4], 2), number(f[5], 3), number(f[6], 3)
    require(scans == SCANS, "scan_count")
    require(half == ((seq - 1) & 1), "half")
    require(half * HALF < after <= before <= (half + 1) * HALF, "ndtr")
    event = dict(kind="summary", seq=seq, ms=ms, half=half, scans=scans,
                 ndtr_before=before, ndtr_after=after, dropped=number(f[7], 8))
    for pin, group in zip(PINS, f[8:], strict=True):
        lo, hi = number(group[:3], 3), number(group[3:6], 3)
        low, high = number(group[6:8], 2), number(group[8:], 2)
        require(lo <= hi and low + high <= scans and
                (lo == 0) == bool(low) and (hi == 4095) == bool(high) and
                (hi == 0) == (low == scans) and (lo == 4095) == (high == scans),
                "range_" + pin)
        event.update({pin + "_min": lo, pin + "_max": hi, pin + "_low": low, pin + "_high": high})
    return event


class Reader:
    """One capture. Never carry values over a restart, missing line or fault."""
    def __init__(self):
        self.events = []
        self.line = 0
        self.previous = None
        self.stopped = False

    def feed(self, at, raw, boot, known):
        self.line += 1
        if raw.startswith(b"ENC_SELF_TEST,") or (self.events and boot != self.events[-1]["boot"]):
            self.previous = None
            self.stopped = False
        # ADCR1 packs hexadecimal words, which can spell "ADCF1" inside a payload.
        if raw.startswith(b"ADCR1,") or not any(tag in raw for tag in TAGS):
            return
        try:
            record = decode(raw)
            if record["kind"] == "fault":
                self.stopped = True
            else:
                require(not self.stopped, "after_fault")
                seq, ms = record["seq"], record["ms"]
                record["paired"] = int(any(k[:2] == (seq, ms) for k in known))
                old = self.previous
                if old is not None:
                    step = (seq - old["seq"]) & MASK
                    elapsed = (ms - old["ms"]) & MASK
                    skipped = (record["dropped"] - old["dropped"]) & MASK
                    require(0 < step < 2**31 and 0 < elapsed < 2**31, "order")
                    require(skipped < step, "drop_count")
                    record.update(irq_delta_ms=elapsed, timing="ok" if elapsed == step*100 else "check",
                                  missing=step-1, skipped=skipped, unknown=step-1-skipped)
                self.previous = record
        except ValueError as exc:
            record = dict(kind="invalid", reason=str(exc))
        self.events.append(dict(pc_time=at, line=self.line, boot=boot, **record))

    def save(self, prefix):
        if self.events:
            path = prefix.with_name(prefix.name + "_adc.csv")
            with path.open("x", newline="", encoding="utf-8-sig") as out:
                writer = csv.DictWriter(out, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(self.events)
