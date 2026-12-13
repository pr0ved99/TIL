"""Counterfactual arrival test for complete recordings, without ROS or robot sockets."""

from datetime import datetime, timezone
import gzip
import json

from amcl_replay import HERE, SRC
from paired_status import Pair
from wifi_motion import Motion, pc_time_ns


def test(folder, mode):
    with gzip.open(folder / "status.ndjson.gz") as source:
        rows = [r for r in map(json.loads, source) if "status" in r]
    t0 = rows[0]["monotonic_ns"]
    start = rows[0]["status"]["uptime_ms"]
    events = []
    for r in rows:
        # The control window was not recorded on the robot. Only the unchanged
        # payload and the primary arrival times were observed. Model a second
        # socket at ESP cadence plus a fixed 3 ms, using the same PC origin.
        dt = r["status"]["uptime_ms"] - start + 3
        alt = dict(
            r,
            monotonic_ns=t0 + dt * 10**6,
            pc_time=datetime.fromtimestamp(
                pc_time_ns(rows[0]) / 1e9 + dt / 1000, timezone.utc
            ).isoformat(),
        )
        events.append(("direct", alt if mode == "browser" else r))
        events.append(("browser", alt if mode == "direct" else r))
    paired = Pair()
    combined = []
    for src, row in sorted(events, key=lambda e: e[1]["monotonic_ns"]):
        record = paired.take(src, row, row["monotonic_ns"])
        if record:
            combined.append(record)
    assert paired.matched and [r["status"] for r in combined] == [r["status"] for r in rows]
    motion = Motion()
    failure = None
    for i, r in enumerate(combined):
        try:
            motion.process(r, pc_time_ns(r))
        except ValueError as err:
            failure = dict(message=str(err), at_row=i + 1)
            break
    gap = max(b["monotonic_ns"] - a["monotonic_ns"] for a, b in zip(combined, combined[1:])) / 1e6
    assert bool(failure) == (mode == "both"), failure
    return dict(
        rows=len(rows),
        mode=mode,
        stats=paired.stats,
        max_gap_ms=round(gap, 3),
        original_status_preserved=True,
        pose_stop=failure,
        report=motion.report(),
    )


if __name__ == "__main__":
    data = {}
    for folder in (HERE.parent / "2026-12-14_sensor_link_18/run06", SRC):
        data[folder.name] = [test(folder, mode) for mode in ("direct", "browser", "both")]
        print(folder.name, [(r["rows"], r["max_gap_ms"], r["pose_stop"]) for r in data[folder.name]])
    (HERE / "full_replay.json").write_text(json.dumps(data, indent=2) + "\n")
