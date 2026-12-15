"""Summarize captured status only. Nothing connects to the robot."""
from datetime import datetime, timedelta, timezone
import gzip
from itertools import groupby
import json
from pathlib import Path
from statistics import median


def kst(row):
    return datetime.fromisoformat(row["pc_time"]).astimezone(
        timezone(timedelta(hours=9))).isoformat(timespec="milliseconds")


def summarize(rows):
    statuses = [r["status"] for r in rows]
    times = [r["elapsed_ms"] for r in rows]
    gaps = [round(b - a, 3) for a, b in zip(times, times[1:])]
    ids = [s["tel_count"] for s in statuses]
    return {
        "start": kst(rows[0]), "end": kst(rows[-1]),
        "reports": len(rows), "unique_tel": len(set(ids)),
        "tel_skipped": sum(max(0, b - a - 1) for a, b in zip(ids, ids[1:])),
        "tel_regressions": sum(b < a for a, b in zip(ids, ids[1:])),
        "esp_boot_ids": sorted({s["boot_id"] for s in statuses}),
        "states": sorted({(s["state"], s["reason"]) for s in statuses}),
        "last_seq_values": sorted({s["last_seq"] for s in statuses}),
        "nonzero_request_or_pwm": sum(any(s[k] != 0 for k in
            ("vx_mmps", "w_mradps", "left_pwm", "right_pwm")) for s in statuses),
        "count_pairs": sorted({(s["left_count"], s["right_count"]) for s in statuses}),
        "cps_pairs": sorted({(s["left_cps"], s["right_cps"]) for s in statuses}),
        "counter_pairs_err_drop": sorted({(s["err"], s["drop"]) for s in statuses}),
        "gyro_present": sum(bool(s["gyro"]) for s in statuses),
        "stm_stale": sum(s["stm_stale"] for s in statuses),
        "max_stm_age_ms": max(s["stm_age_ms"] for s in statuses),
        "max_gap_ms": max(gaps, default=None),
        "median_gap_ms": round(median(gaps), 3) if gaps else None,
        "gaps_ge_200_ms": sum(g >= 200 for g in gaps),
    }


def main():
    with gzip.open(Path(__file__).with_name("observe.jsonl.gz"), "rt") as f:
        rows = [r for r in map(json.loads, f) if "status" in r]
    sections = [summarize(list(group)) for _, group in groupby(
        rows, key=lambda r: (r["status"]["state"], r["status"]["reason"]))]
    print(json.dumps({"all": summarize(rows), "sections": sections}, indent=2))


if __name__ == "__main__":
    main()
