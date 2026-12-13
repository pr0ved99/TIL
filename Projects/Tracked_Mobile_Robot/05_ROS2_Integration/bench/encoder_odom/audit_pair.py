"""Compare same-PC receiver callbacks from a finished, paired capture. Never contact the robot."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from wifi_samples import HOLD_MS


def audit(direct, browser, combined):
    def key(row):
        s = row["status"]
        return s["boot_id"], s["uptime_ms"]

    def index(rows):
        records = {key(r): r for r in rows}
        if len(records) != len(rows):
            raise ValueError("Repeating broadcast identity")
        return records

    def gaps(rows):
        intervals = [(b["monotonic_ns"] - a["monotonic_ns"]) / 1e6 for a, b in zip(rows, rows[1:])]
        if not intervals or min(intervals) <= 0:
            raise ValueError("Missing stream or non-increasing local time")
        return dict(
            rows=len(rows),
            max_ms=round(max(intervals), 3),
            over_limit=sum(i > HOLD_MS for i in intervals),
        )

    d, m = index(direct), index(combined)
    # The UI may have been collecting for longer. Keep only the captured ESP epoch.
    first, last = key(direct[0]), key(direct[-1])
    if any(k[0] != first[0] for k in d):
        raise ValueError("More than one boot")
    ui = [r for r in browser if "status" in r and first <= key(r) <= last]
    b = index(ui)
    common = set(d) & set(b)
    if len(common) < 2 or any(d[k]["status"] != b[k]["status"] for k in common):
        raise ValueError("Insufficient common data or conflicting payload")
    delta = [(d[k]["monotonic_ns"] - b[k]["monotonic_ns"]) / 1e6 for k in common]
    sources = {"direct": d, "browser": b}
    for k, r in m.items():
        original = sources[r["observed_on"]][k]
        if any(original[f] != r[f] for f in ("monotonic_ns", "pc_time", "status")):
            raise ValueError("Rewritten timestamp or payload")
    return dict(
        direct=gaps(direct),
        browser=gaps(ui),
        combined=gaps(combined),
        identical_pairs=len(common),
        only_direct=len(d) - len(common),
        only_browser=len(b) - len(common),
        missing_in_combined=len((set(d) | set(b)) - set(m)),
        selected=Counter(r["observed_on"] for r in combined),
        direct_late_250ms=sum(v > HOLD_MS for v in delta),
        browser_late_250ms=sum(v < -HOLD_MS for v in delta),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("browser", type=Path)
    args = parser.parse_args()
    with (
        gzip.open(args.folder / "direct.ndjson.gz") as direct,
        args.browser.open() as browser,
        gzip.open(args.folder / "status.ndjson.gz") as combined,
    ):
        print(
            json.dumps(
                audit(*[list(map(json.loads, f)) for f in (direct, browser, combined)]), indent=2
            )
        )
