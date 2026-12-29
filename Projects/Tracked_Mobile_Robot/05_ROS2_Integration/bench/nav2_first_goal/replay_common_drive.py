"""Replay archived goals through the PC interface. Never publish or open a device."""
import argparse
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path

from drive_converter import AxisPI, Identity, Receiver, StartPI, browser_set, ros2_set
from replay_forward import LOG, MM_PER_COUNT, PERIOD, ROUTES, SOURCE, read, write

# Fixed PI example from start_config.md. Do not truncate the traces at 2 s.
AXIS = AxisPI(150, 180, 100, 200, False, 150)
CONFIG = StartPI(AXIS, AXIS, 250, 0, True, 0, 0)
LIMIT = 500
BOOTS = (11, 22)  # Synthetic, one pair of board boots per independent trace.


def inputs(case):
    folder = SOURCE / case
    samples = json.loads((folder / "source.json").read_text())
    by_seq = {seq: (stamp, twist, at) for _, seq, stamp, twist, _, at in samples}
    dispatched = read(folder / "targets.csv")
    direct = [r for r in read(LOG / "2026-12-18_sensor_link_103/targets.csv") if r["case"] == case]
    data = []
    for raw, ref in zip(dispatched, direct, strict=True):
        at, seq = int(raw["ms"]), int(raw["sample"])
        stamp, twist, received = by_seq[seq]
        assert received <= at and stamp == at - int(raw["age_ms"])
        assert (at, seq, stamp) == tuple(int(ref[k]) for k in ("ms", "sample", "stamp"))
        data.append((at, seq, stamp, twist, (int(ref["goal_L"]), int(ref["goal_R"]))))
    end = json.loads((folder / "receiver.json").read_text())
    assert end["stop_ms"] == samples[-1][-1] and end["stop_ms"] > data[-1][0]
    return data, end, samples[-1]


def compare_sources(data):
    """Use independent grants. Compare payloads without equating the identities."""
    ros = Identity("ros2", *BOOTS, 1)
    browser = Identity("browser", *BOOTS, 1)
    result = []
    for at, seq, stamp, twist, pair in data:
        a = ros2_set(ros, seq, stamp, at, twist, mm_per_count=MM_PER_COUNT)
        b = browser_set(browser, seq, stamp, at, *pair)
        assert a and b and a.session != b.session
        assert (a.target_seq, a.left_cps, a.right_cps, a.remaining_ms) == (
            b.target_seq, b.left_cps, b.right_cps, b.remaining_ms)
        result.append((at, a, b))
    return result


def simulate(packets, end, last, phase, owner):
    """At a tie, handle stop first, then SET, then the 100 ms selection."""
    rx = Receiver(*BOOTS, LIMIT)
    key = rx.begin(0, owner, CONFIG)
    index = 1 if owner == "ros2" else 2
    stop = end["stop_ms"]
    applied = {}
    tick = phase
    for i, item in enumerate(packets):
        at, packet = item[0], item[index]
        next_at = packets[i + 1][0] if i + 1 < len(packets) else stop
        ack = rx.receive(at, packet, transit_ms=0)
        assert ack and ack.state == "ACCEPTED" and ack.accepted_seq == packet.target_seq
        while tick < next_at:
            feedback = rx.tick(tick)
            assert tick >= at and feedback.state == "APPLIED"
            assert feedback.applied_seq == packet.target_seq
            assert rx.selected == (packet.left_cps, packet.right_cps)
            applied.setdefault(packet.target_seq, tick)
            tick += PERIOD
    if end["reason"] == "zero":
        # The arrival trace contains a zero. Completion is a separate synthetic event.
        _, seq, stamp, twist, _, _ = last
        zero = (ros2_set(key, seq, stamp, stop, twist, mm_per_count=MM_PER_COUNT)
                if owner == "ros2" else browser_set(key, seq, stamp, stop, 0, 0))
        paused = rx.receive(stop, zero, transit_ms=0)
        assert paused.state == "OUTPUT_OFF" and paused.end_reason == "NONE"
        assert rx.drive.active and rx.selected == (0, 0)
        reason = "COMPLETE"
    else:
        assert end["reason"] == last[4] == "cancel"
        reason = "CANCEL"
    final = rx.end(stop, key, reason)
    assert final and final.state == "OUTPUT_OFF" and final.end_reason == reason
    assert not rx.drive.active and rx.selected == (0, 0)
    return applied, final


def delayed_update(packets):
    """Hold the third dispatch until the second expires, on both input paths."""
    for index, owner in ((1, "ros2"), (2, "browser")):
        rx = Receiver(*BOOTS, LIMIT)
        key = rx.begin(0, owner, CONFIG)
        for row in packets[:2]:
            assert rx.receive(row[0], row[index], transit_ms=0).state == "ACCEPTED"
        assert rx.tick(100).applied_seq == 2
        # Sample 2 originated at 49 ms, went out at 82 ms, and expires at 249 ms.
        assert rx.receive(200, packets[1][index], transit_ms=118) is None
        assert rx.poll(248).state == "APPLIED"
        third = packets[2]
        assert rx.receive(249, third[index], transit_ms=249 - third[0]) is None
        off = rx.feedback
        assert off.end_reason == "TARGET_EXPIRED" and off.state == "OUTPUT_OFF"
        assert rx.selected == (0, 0) and rx.begin(250, owner, CONFIG) is None
        # Only a synthetic witness in this branch. The route logs have no stop proof.
        assert rx.stopped(replace(off, state="STOPPED"))
        assert rx.begin(251, owner, CONFIG).session_id > key.session_id
        assert rx.receive(252, third[index], transit_ms=252 - third[0]) is None
        assert rx.selected == (0, 0)
    print("delayed third target: both sessions expired at 249 ms, stale update ignored")


def historical_rejections(records):
    """112's independent forward PI comparisons, using the old 10-CPS grid."""
    plans = read(LOG / "2026-12-20_sensor_link_112/commands.csv")
    changed = 0
    rejected = {}
    prev = None
    for plan, row in zip(plans, records, strict=True):
        pair = row["left_cps"], row["right_cps"]
        assert pair == (int(plan["goal_L"]), int(plan["goal_R"]))
        assert (int(plan["sample"]), int(plan["ms"])) == (row["seq"], row["ms"])
        assert row["phases_selected"] == int(plan["selected_offsets"])
        rounded = tuple((v + 5) // 10 * 10 for v in pair)
        if prev and rounded != prev:
            changed += 1
            dl, dr = (now - old for old, now in zip(prev, rounded))
            if any(abs(delta) not in (0, 10, 50, 100) for delta in (dl, dr)):
                rejected[row["seq"]] = dict(old_delta_L=dl, old_delta_R=dr, **row)
        prev = rounded
    assert changed == 70 and len(rejected) == 14
    return list(rejected.values())


def replay():
    records = []
    rejected = []
    for case in ROUTES:
        data, end, last = inputs(case)
        packets = compare_sources(data)
        hits = Counter()
        selected, final = simulate(packets, end, last, 0, "ros2")
        for phase in range(PERIOD):
            ros = (selected, final) if not phase else simulate(packets, end, last, phase, "ros2")
            manual = simulate(packets, end, last, phase, "browser")
            assert ros[0] == manual[0]
            assert (ros[1].accepted_seq, ros[1].applied_seq, ros[1].end_reason) == (
                manual[1].accepted_seq, manual[1].applied_seq, manual[1].end_reason)
            hits.update(ros[0].keys())
        case_rows = []
        for i, (at, packet, _) in enumerate(packets):
            seq = packet.target_seq
            if seq in selected:
                outcome = "APPLIED"
            elif i + 1 < len(packets):
                outcome = "SUPERSEDED"
            else:
                outcome = "PAUSED" if end["reason"] == "zero" else "CANCELLED"
            case_rows.append(dict(case=case, number=i + 1, seq=seq, ms=at,
                                  left_cps=packet.left_cps, right_cps=packet.right_cps,
                                  remaining_ms=packet.remaining_ms, accepted=1, phase0=outcome,
                                  applied_ms=selected.get(seq, ""), phases_selected=hits[seq]))
        records.extend(case_rows)
        if case == "arrive":
            rejected = historical_rejections(case_rows)
            delayed_update(packets)
        print(case, len(packets), dict(Counter(r["phase0"] for r in case_rows)), final)
    assert len(records) == 337
    print("old rejects:", len(rejected), dict(Counter(r["phase0"] for r in rejected)))
    return records, rejected


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions for the offline replay")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="optional directory for generated CSVs")
    args = parser.parse_args()
    all_rows, old_changes = replay()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        write(args.out / "targets.csv", all_rows)
        write(args.out / "changes.csv", old_changes)
