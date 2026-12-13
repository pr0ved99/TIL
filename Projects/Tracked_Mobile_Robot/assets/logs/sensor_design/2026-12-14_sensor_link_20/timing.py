"""Check HTTP timeout phase and status batching from stored logs only."""

from datetime import datetime
import gzip
import json
from pathlib import Path
import re

here = Path(__file__).resolve().parent
base = here.parent / "2026-12-14_sensor_link_19"
timeouts = []
for run in ("run01", "run02"):
    folder = base / run
    with gzip.open(folder / "status.ndjson.gz") as f:
        rows = [r for r in map(json.loads, f) if "status" in r]
    stamps = [datetime.fromisoformat(r["pc_time"]).timestamp() for r in rows]
    pattern = r"\[(\d+\.\d+)\].*?TimeoutError:.*?phase=headers .*?total_ms=([0-9.]+) reused=True"
    for t, total in re.findall(pattern, (folder / "scan.log").read_text()):
        request = float(t) - float(total) / 1000
        i = next(i for i, s in enumerate(stamps) if s >= request)
        assert i
        timeouts.append(
            dict(
                run=run,
                warning_unix_s=float(t),
                wait_ms=float(total),
                inferred_request_phase_ms=round(request % 2 * 1000, 2),
                status_interval_ms=round(1000 * (stamps[i] - stamps[i - 1]), 2),
                tcp_ooo_delta=rows[i]["tcp_rx"]["rcv_ooopack"] - rows[i - 1]["tcp_rx"]["rcv_ooopack"],
            )
        )
assert len(timeouts) == 8
(here / "timing.json").write_text(json.dumps(timeouts, indent=2) + "\n")
print([(r["inferred_request_phase_ms"], r["status_interval_ms"], r["tcp_ooo_delta"]) for r in timeouts])
