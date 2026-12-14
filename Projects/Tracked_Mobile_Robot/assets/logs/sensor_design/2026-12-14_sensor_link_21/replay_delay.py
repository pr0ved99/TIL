"""Inject an ordered receive stall in memory. Do not open sockets, run ROS or modify source logs."""
from datetime import datetime, timedelta
import json

from verify import HERE, data, Motion, pc_time_ns
from paired_status import Pair


GAP_US = 408_830  # SENSOR-LINK-19 observed peak, rounded to 0.01 ms


def simulate_stall(rows, anchor):
    # Model buffered delivery in sequence. Retain the payload, including the device clocks.
    pending = rows[anchor]["monotonic_ns"] + GAP_US * 1000
    delayed = rows[:anchor+1]
    for row in rows[anchor+1:]:
        wait_us = (pending - row["monotonic_ns"] + 999) // 1000
        if wait_us <= 0:
            break
        wall = datetime.fromisoformat(row["pc_time"]) + timedelta(microseconds=wait_us)
        delayed.append(dict(row, pc_time=wall.isoformat(),
                            monotonic_ns=row["monotonic_ns"] + wait_us * 1000))
        pending = delayed[-1]["monotonic_ns"] + 100_000
    return delayed + rows[len(delayed):]


def gap_ms(rows):
    intervals = [(b["monotonic_ns"] - a["monotonic_ns"]) / 1e6 for a,b in zip(rows,rows[1:])]
    assert min(intervals) > 0
    return round(max(intervals),3)


def run(original, anchor, mode):
    streams = {src: simulate_stall(rows, anchor) if mode in (src, "both") else rows
               for src, rows in original.items()}
    events = [(src,r) for src,rows in streams.items() for r in rows]
    merge = Pair()
    combined = []
    # Feed by synthetic callback time. This excludes process scheduling and actual file I/O.
    for src, row in sorted(events, key=lambda event: event[1]["monotonic_ns"]):
        item = merge.take(src, row, row["monotonic_ns"])
        if item:
            combined.append(item)
    assert merge.matched
    assert [r["status"] for r in combined] == [r["status"] for r in original["direct"]]
    motion = Motion()
    error = None
    for index, row in enumerate(combined):
        try:
            motion.process(row, pc_time_ns(row))
        except ValueError as exc:
            error = {"row":index+1, "reason":str(exc)}
            break
    assert bool(error) == (mode == "both"), error
    if error:
        assert index == anchor + 1 and "250 ms" in error["reason"]
    return dict(delayed=mode, after_row=anchor+1,
                direct_max_ms=gap_ms(streams["direct"]), browser_max_ms=gap_ms(streams["browser"]),
                combined_max_ms=gap_ms(combined), original_payloads_in_order=len(combined),
                motion_stop=error)


def replay():
    folder = HERE / "run01"
    direct = data(folder / "direct.ndjson.gz")
    by_id = {(r["status"]["boot_id"],r["status"]["uptime_ms"]): r
             for r in data(folder / "browser.ndjson.gz")}
    ui = [by_id[(r["status"]["boot_id"],r["status"]["uptime_ms"])] for r in direct]
    assert all(d["status"] == b["status"] for d,b in zip(direct,ui))
    streams = {"direct":direct, "browser":ui}
    # Before, during and after the hand movement. Separate, deterministic tests.
    anchors = [next(i for i,r in enumerate(direct) if r["monotonic_ns"] >=
                    direct[0]["monotonic_ns"] + t*10**9) for t in (12,22,120)]
    return [run(streams,anchor,mode) for anchor in anchors for mode in ("direct","browser","both")]


if __name__ == "__main__":
    print(json.dumps(replay(),indent=2))
