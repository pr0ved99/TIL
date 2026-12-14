"""Recompute the final continuous zero interval from ROOM-02. No network or ROS."""
from datetime import datetime
import gzip
import json
from pathlib import Path
from zoneinfo import ZoneInfo

folder = Path(__file__).resolve().parent
source = folder.parent / "2026-12-14_room_02/run02/browser.ndjson.gz"
with gzip.open(source) as stream:
    rows = [r for r in map(json.loads, stream) if "status" in r]
states = [r["status"] for r in rows]
outputs = "vx_mmps w_mradps left_pwm right_pwm left_cps right_cps".split()
end = next(i for i, s in enumerate(states) if s["reason"] == "ESTOP_ACTIVE")
begin = 1 + max(i for i in range(end) if any(states[i][k] for k in outputs))
interval = states[begin:end]
assert all(s["state"] == "ARMED" and s["reason"] == "NONE" and s["startup_state"] == "READY"
           and s["stm_connected"] and not s["stm_stale"] and s["encoder_valid"]
           and s["encoder_arm_valid"] and not s["err"] and not s["drop"] for s in interval)
assert len({(s["boot_id"], s["encoder_arm_seq"]) for s in interval}) == 1
def at(i):
    return datetime.fromisoformat(rows[i]["pc_time"]).astimezone(ZoneInfo("Asia/Seoul")).isoformat()
def vals(key):
    return [r[key] for r in interval]
def span(key):
    a = vals(key)
    return [min(a), max(a)]
def steps(key):
    a = vals(key)
    return sorted(set(y-x for x, y in zip(a, a[1:])))
assert steps("tel_count") == [0, 1] and steps("stm_t_ms") == [0, 100]
result = dict(first=at(begin), last=at(end-1), estop=at(end), rows=len(interval),
              stm_span_ms=interval[-1]["stm_t_ms"] - interval[0]["stm_t_ms"],
              reports=len(set(vals("tel_count"))), tel_count=span("tel_count"),
              arm_seq=interval[0]["encoder_arm_seq"], last_seq=span("last_seq"),
              seq_delta=interval[-1]["last_seq"] - interval[0]["last_seq"],
              seq_steps=steps("last_seq"), cmd_age_ms=span("command_age_ms"),
              stm_age_ms=span("stm_age_ms"), state_after=states[end]["state"],
              reason_after=states[end]["reason"])
print(json.dumps(result, indent=2))
