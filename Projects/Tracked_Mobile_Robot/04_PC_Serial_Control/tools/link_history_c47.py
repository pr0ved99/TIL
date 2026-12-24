"""Compare downloaded C-47 events with a read-only C-46 status.jsonl capture."""
import argparse
import json
from pathlib import Path

MASK = (1 << 32) - 1


def uint(n):
    return type(n) is int and 0 <= n <= MASK


def compare(record, statuses):
    """Keep the browser's verdict separate from the independently sampled HTTP data."""
    if not isinstance(record, dict) or record.get("schema") != 47:
        raise ValueError("C-47 record required")
    result = {key: record.get(key) for key in
              ("utc", "side", "boot", "session", "sent", "accepted", "trigger",
               "phase", "reason", "echoes", "end", "proof")}
    result.update(matched_ticks=[], conflicting_ticks=[], comparison="no_pair")
    p = record.get("proof")
    if not isinstance(p, dict) or p.get("stage") != 3:
        return result
    ticks = (p.get("first"), p.get("second"))
    identifiers = (record.get("boot"), p.get("stm"), p.get("stop"))
    if (not all(uint(n) and n for n in identifiers)
            or not all(uint(n) for n in (*ticks, p.get("ack")))
            or (ticks[1] - ticks[0]) & MASK != 100
            or (ticks[0] - p["ack"]) & MASK >= 400
            or (record.get("end"), record.get("phase")) not in
               (("complete", "LINK_OK"), ("aborted", "LINK_ABORTED"))
            or not uint(record.get("echoes")) or record["echoes"] > 45
            or record["end"] == "complete" and record["echoes"] != 45):
        result["comparison"] = "invalid_pair"
        return result
    matched, conflict = set(), set()
    for msg in statuses:
        if not isinstance(msg, dict) or msg.get("source") != "STM_UART":
            continue
        pair = msg.get("pair41")
        if not isinstance(pair, dict) or msg.get("stm_stale") is not False:
            continue
        key = msg.get("boot_id"), pair.get("stm"), msg.get("last_seq")
        tick = msg.get("stm_t_ms")
        if not all(map(uint, key)) or key != identifiers or not uint(tick) or tick not in ticks:
            continue
        zero = all(type(msg.get(k)) is int and msg[k] == 0
                   for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
        if (zero and pair.get("drive") is False and msg.get("encoder_valid") is True
                and msg.get("state") == "FAULT" and msg.get("reason") == "ESTOP_ACTIVE"):
            matched.add(tick)
        else:
            conflict.add(tick)
    result.update(matched_ticks=[t for t in ticks if t in matched - conflict],
                  conflicting_ticks=[t for t in ticks if t in conflict],
                  comparison="conflict" if conflict else ("not_seen", "partial", "both_seen")[len(matched)])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path, help="TMR_C47_*.json")
    parser.add_argument("status", type=Path, help="C-46 status.jsonl")
    args = parser.parse_args()
    records = json.loads(args.journal.read_text(encoding="utf-8"))
    if not isinstance(records, list) or len(records) > 20:
        parser.error("expected a C-47 array of up to 20 records")
    with args.status.open(encoding="utf-8") as source:
        statuses = [json.loads(line) for line in source if line.strip()]
    result = [compare(row, statuses) for row in records]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if any(r["comparison"] in ("invalid_pair", "conflict") for r in result):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
