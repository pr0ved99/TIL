"""Read two local copies of the same ESP broadcast. This process never opens a socket."""

import argparse
from collections import Counter, OrderedDict
import gzip
import json
from pathlib import Path
import time
import zlib

from wifi_samples import HOLD_MS


class Pair:
    """Keep one earliest observation, never fabricate a missing sample or refresh its age."""

    def __init__(self):
        self.boot = self.origin = self.stamp = self.first = self.high = None
        self.clock = {}
        self.seen = OrderedDict()
        self.waiting = OrderedDict()
        self.matched = False
        self.stats = Counter()

    def take(self, src, row, now):
        if src not in ("direct", "browser"):
            raise ValueError("Unknown source")
        s = row["status"]
        stamp, boot, up = row["monotonic_ns"], s["boot_id"], s["uptime_ms"]
        if any(type(k) is not int or k < 0 for k in (stamp, boot, up)) or stamp > now:
            raise ValueError("Invalid time or boot ID")
        if self.boot is None:
            self.boot = boot
        elif self.boot != boot:
            raise ValueError("Controller boot changed")
        if src in self.clock:
            last_stamp, last_up, last_boot = self.clock[src]
            if last_boot != boot or stamp <= last_stamp or up <= last_up:
                raise ValueError("Source restarted or time moved backwards")
        self.clock[src] = stamp, up, boot
        if not self.matched and src == "browser" and up not in self.seen:
            self.waiting[up] = s
            if len(self.waiting) > 128:
                self.waiting.popitem(last=False)
            return
        if self.first is None:
            self.origin, self.first = stamp, up
        if src == "direct" and up in self.waiting:
            if self.waiting[up] != s:
                raise ValueError("Unequal status at same ESP time")
            self.matched = True
            self.stats["copies"] += 1
            self.waiting.clear()
        if up in self.seen:
            if self.seen[up] != s:
                raise ValueError("Unequal status at same ESP time")
            self.stats["copies"] += 1
            self.matched = True
            return
        if up < self.first:
            return
        if self.high is not None and up <= self.high:
            self.stats["late"] += 1
            return
        if now - stamp > HOLD_MS * 1_000_000 or (self.stamp is not None and stamp <= self.stamp):
            raise ValueError("Stale or reversed observation")
        self.seen[up] = s
        if len(self.seen) > 128:
            self.seen.popitem(last=False)
        self.high, self.stamp = up, stamp
        self.stats[src] += 1
        return dict(row, observed_on=src, elapsed_ms=(stamp - self.origin) / 1e6)


class Tail:
    def __init__(self, stream, compressed):
        self.stream = stream
        self.inflate = zlib.decompressobj(31) if compressed else None
        self.rest = b""

    def read(self):
        fresh = self.stream.read(65536)
        if self.inflate:
            fresh = self.inflate.decompress(fresh)
        *lines, self.rest = (self.rest + fresh).split(b"\n")
        if len(self.rest) > 16384 or any(len(line) > 16384 for line in lines):
            raise ValueError("Oversized status row")
        return [json.loads(line) for line in lines]


def combine(direct, browser, output):
    pair = Pair()
    if output.exists() or output.with_suffix(".matched").exists():
        raise FileExistsError(output)
    with browser.open("rb") as ui:
        # Ignore old UI activity, including any older ESP boot.
        ui.seek(0, 2)
        limit = time.monotonic() + 10
        while not direct.exists():
            if time.monotonic() > limit:
                raise TimeoutError("No new capture")
            time.sleep(0.005)
        with direct.open("rb") as inp, gzip.open(output, "xt") as dest:
            sources = {"direct": Tail(inp, True), "browser": Tail(ui, False)}
            try:
                while True:
                    batch = []
                    for src, reader in sources.items():
                        for r in reader.read():
                            if "status" not in r:
                                raise ValueError("Status session ended")
                            batch.append((r["monotonic_ns"], src, r))
                    for _, src, row in sorted(batch, key=lambda item: item[0]):
                        item = pair.take(src, row, time.monotonic_ns())
                        if item is not None:
                            dest.write(json.dumps(item, separators=(",", ":")) + "\n")
                            dest.flush()
                    if pair.matched and not output.with_suffix(".matched").exists():
                        output.with_suffix(".matched").touch(exist_ok=False)
                    if sources["direct"].inflate.eof:
                        break
                    if not pair.matched and time.monotonic() > limit:
                        raise TimeoutError("No matching ESP broadcasts")
                    time.sleep(0.002)
            finally:
                print(json.dumps(dict(matched=pair.matched, **pair.stats)), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("direct", "browser", "output"):
        p.add_argument(field, type=Path)
    args = p.parse_args()
    try:
        combine(args.direct, args.browser, args.output)
    except KeyboardInterrupt:
        pass
