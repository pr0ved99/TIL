"""Verify the 22:47 stationary live capture offline, including the shutdown tail."""
import gzip
import json
import re

import numpy as np

from verify import HERE, cost, live, require, verify
from room_still import StillWindow


def load(name):
    return json.loads((HERE / name).read_text())


def read(name):
    with gzip.open(HERE / name) as f:
        return list(map(json.loads, f))


def capture(scans, finish_ns):
    rows, tail = read("status.ndjson.gz"), read("final_low.ndjson.gz")
    all_rows = rows + tail
    require(len(rows) >= 100 and len(tail) >= 100, "missing telemetry")
    require(np.diff([r["monotonic_ns"] for r in all_rows]).min() > 0, "receipt order")
    require(all(r["status"]["k1"]["state"] == "BOTH_LOW" for r in rows[:100]+tail), "low rails")
    states = [r["status"] for r in all_rows]
    boots = {(s["boot_id"], s["pair41"]["stm"]) for s in states}
    require(len(boots) == 1, "changed boot")
    for s in states:
        require(s["pair41"]["state"] == "MATCH" and s["pair41"]["mode"] == "TRK183"
                and s["reason"] == "ESTOP_ACTIVE" and s["state"] == "FAULT"
                and s["stm_connected"] and not s["stm_stale"] and s["encoder_valid"]
                and s["k1"]["valid"] and s["k1"]["j8_uv"] <= 60_000 and s["err"] == 1
                and not any(s[k] for k in ["left_pwm", "right_pwm", "vx_mmps", "w_mradps", "drop"]),
                "unexpected board state")
    require(all(r["capture_timing"]["control_frames"] == 0 for r in all_rows), "control frames")
    require(all(r["status"]["left_cps"] == r["status"]["right_cps"] == 0 for r in tail),
            "motion after shutdown")
    high = [i for i, r in enumerate(rows) if r["status"]["k1"]["state"] == "J7_ONLY"]
    require(high == list(range(high[0], high[-1]+1)), "broken J7 interval")
    gate, ready = StillWindow(), None
    for row in rows[:high[-1]+1]:
        if gate.feed(row) and ready is None:
            ready = live.pc_ns(row)
    require(ready is not None and ready < scans[0] < finish_ns < scans[-1] <
            live.pc_ns(rows[high[-1]+1]), "unexpected scan window")
    for i in high:
        try:
            live.check_status(states[i], next(iter(boots)))
        except ValueError as exc:
            require(str(exc) == "voltage changed", "unexpected rejection")
        else:
            raise ValueError("motor gate was open")
    return dict(rows=len(rows), j7_only=len(high), last_low=len(tail),
                max_j8_uv=max(s["k1"]["j8_uv"] for s in states),
                settle_to_first_scan_ms=round((scans[0]-ready)/1e6, 3),
                high_to_finish_s=round((finish_ns-live.pc_ns(rows[high[0]]))/1e9, 3))


def analyze():
    result = verify(HERE, HERE, False)
    doc, done, end = [load(n) for n in ("preview.json", "measurement.json", "mapper_end.json")]
    scans, (offset, yaw) = cost.read_scans(HERE.name, "/c1_map/scan")
    times = [live.stamp(scan) for scan in scans]
    ids = list(map(int, re.findall(r"Published C1 scan (\d+)", (HERE / "scan.log").read_text())))
    require(ids == list(range(1, len(scans)+1)), "scan sequence")
    require(done["halt"] is None and done["grid"]["grid_sha256"] == doc["map_sha256"] and
            doc["canceled_at"]["system_ns"] < done["pc_ns"] < end["pc_ns"] and
            end["forwarded"] == len(scans) and end["halt"] == "C1 data stale", "capture end")
    result["status"] = capture(times, done["pc_ns"])
    near = []
    for i, s in enumerate(scans):
        r = np.asarray(s.ranges)
        idx = np.flatnonzero(np.isfinite(r) & (r >= s.range_min) & (r <= s.range_max))
        a = yaw + s.angle_min + idx * s.angle_increment
        xy = offset + r[idx, None] * np.column_stack((np.cos(a), np.sin(a)))
        inside = xy[np.linalg.norm(xy, axis=1) < .23]
        if len(inside):
            require((inside[:, 0] > 0).all() and times[i] > done["pc_ns"], "early or rear hit")
            near.append(i)
    result["scans"] = dict(total=len(scans), at_finish=done["forwarded"],
                           max_gap_ms=round(float(np.diff(times).max())/1e6, 3),
                           first_near=near[0]+1, with_near=len(near),
                           near_after_finish_s=round((times[near[0]]-done["pc_ns"])/1e9, 3))
    return result


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2))
