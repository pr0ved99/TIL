"""SENSOR-LINK 95. Replay archived host events, never connect to a device or ROS."""
import argparse
from collections import defaultdict
import csv
from itertools import product
import json
from math import isclose
from pathlib import Path
from statistics import mean
import sys

from pair_pi import PairPI, ZERO, limit_pair, supported, integer_goals, MAX_CPS

ROOT = Path(__file__).resolve().parents[3]
LOG = ROOT / "assets/logs/sensor_design"
SOURCE = LOG / "2026-12-17_sensor_link_89"
TESTS = ROOT / "03_Firmware/tests"
sys.path[:0] = [str(LOG/"2026-12-14_sensor_link_31"), str(TESTS), str(TESTS/"duty_bench_candidate")]
from bridge import Sample, Trial, INPUT_EXPIRY_MS, track_targets
from analyze_encoder_distance import coefficient, DEFAULT_MODEL
from speed_p66 import Track, Line, DUTIES, DT, TAUS, DELAYS, FITS

MM_PER_COUNT = float(coefficient(json.loads(DEFAULT_MODEL.read_text())))
ROUTES = ("arrive", "cancel", "cancel100")


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def events(folder):
    """Reconstruct the bridge decisions using its recorded receive and dispatch times."""
    original = json.loads((folder/"receiver.json").read_text())
    issued = read(folder/"targets.csv")
    incoming = defaultdict(list)
    stops = {}
    for owner, number, stamp, values, reason, at in json.loads((folder/"source.json").read_text()):
        incoming[at].append(Sample(owner, number, stamp, tuple(values)))
        if reason != "forward":
            stops[at] = reason
    end = original["stop_ms"]
    if original["reason"] == "owner_closed":
        stops[end] = "owner_closed"
    trial = Trial(1)
    dispatched = {int(row["ms"]): int(row["sample"]) for row in issued}
    for at in sorted(set(incoming) | set(dispatched) | {end}):
        batch = incoming[at]
        # Receive and dispatch can be separate polls in the same millisecond.
        # Resolve only such ties with the recorded sequence, then check every frame.
        if at in dispatched and batch and batch[-1].number > dispatched[at]:
            split = next(i for i, x in enumerate(batch) if x.number > dispatched[at])
            trial.tick(at, batch[:split])
            batch = batch[split:]
        trial.tick(at, batch, stops.get(at))
    assert trial.closed == original["reason"]
    assert trial.frames[-1].kind == "DISARM" and trial.frames[-1].at == end
    for frame, row in zip(trial.frames[:-1], issued, strict=True):
        assert frame.kind == "CMD"
        assert (frame.at, frame.sample.number, frame.at-frame.sample.stamp_ms, frame.v, frame.w) == tuple(
            int(row[k]) for k in ("ms", "sample", "age_ms", "vx_mmps", "w_mradps"))
    return trial


def targets(trial, folder):
    """Audit even commands beyond the simulated stop, without applying them."""
    requests = {}
    audit = []
    rows = read(folder/"cps.csv") if folder.name in ROUTES else None
    for i, frame in enumerate(trial.frames[:-1]):
        ideal = tuple(x / MM_PER_COUNT for x in track_targets(frame.v, frame.w))
        pair = limit_pair(*ideal)
        assert isclose(ideal[0]*pair[1], ideal[1]*pair[0], abs_tol=1e-8)
        if rows is not None:
            row = rows[i]
            assert (frame.at, frame.sample.number) == (int(row["host_ms"]), int(row["sample"]))
            for x, field in zip((*ideal, *pair), ("ideal_left", "ideal_right", "scaled_left", "scaled_right")):
                assert isclose(x, float(row[field]), abs_tol=0.000051)
        requests[frame.at] = (frame.sample.stamp_ms, pair)
        trimmed = tuple(max(-MAX_CPS, min(MAX_CPS, x)) for x in ideal)
        rounded = integer_goals(pair)
        audit.append(dict(route=folder.name, ms=frame.at, sample=frame.sample.number,
                          raw_L=round(ideal[0], 4), raw_R=round(ideal[1], 4),
                          scaled_L=round(pair[0], 4), scaled_R=round(pair[1], 4),
                          integer_L=rounded[0], integer_R=rounded[1], in_band=int(supported(pair)),
                          turn_lost_clipped=int(ideal[0] != ideal[1] and trimmed[0] == trimmed[1]),
                          turn_lost_scaled=int(ideal[0] != ideal[1] and rounded[0] == rounded[1])))
    if rows is not None:
        assert len(rows) == len(audit)
    return requests, audit


def lines(fold):
    fits = read(LOG/"2026-12-16_sensor_link_66/fits.csv")
    return {row["series"]: Line(float(row["slope"]), float(row["intercept"]))
            for row in fits if row["fit"] == fold and row["direction"] == "F"}


def simulate(trial, requests, label, mode="PI", tau=150, delay=0, fold="all"):
    # The three captures contain forward motion only. Begin with the same rolling
    # initial condition in each comparison, without simulating a motor start.
    assert DT == .1 and all(x > 0 for _, pair in requests.values() for x in pair)
    fit = lines(fold)
    tracks = [Track(fit["dual_"+side], 320., 320, 70) for side in "LR"]
    control = PairPI(mode, INPUT_EXPIRY_MS)
    history = []
    start, end = min(requests), trial.frames[-1].at
    for now in range(start, end+1):
        if now == end:
            control.stop(trial.closed)
        elif now in requests:
            control.receive(now, *requests[now])
        else:
            control.poll(now)
        if control.closed:
            break
        if (now-start) % 100:
            continue
        # Quantize the completed interval before the new output can affect it.
        if history:
            for track, setting in zip(tracks, control.pm):
                track.advance(setting, tau, delay)
        measured = tuple(int(t.measured) for t in tracks)
        pm = control.update(now, measured)
        if control.closed:
            break
        if any(v not in DUTIES for v in pm):
            control.stop("outside_fit")
            break
        history.append(dict(route=label, mode=mode, ms=now, goal_L=control.goals[0],
                            goal_R=control.goals[1], measured_L=measured[0], measured_R=measured[1],
                            pwm_L=pm[0], pwm_R=pm[1], I_L_micro=control.integral[0], I_R_micro=control.integral[1]))
    assert control.closed and history and control.pm == control.integral == ZERO
    reason = control.closed
    # Neither a stale command nor a fresh one can bring back a closed trial.
    for stamp in (start, end+1):
        control.receive(end+1, stamp, (320, 320))
        assert control.update(end+1, (320, 320)) == ZERO and control.closed == reason
    result = dict(route=label, mode=mode, tau_ms=tau, delay_ms=delay*100, fold=fold,
                  updates=len(history), stop_ms=now, reason=reason, original_stop_ms=end,
                  original_reason=trial.closed, final_L=control.pm[0], final_R=control.pm[1])
    return result, history


def score(ticks):
    # Each goal is held until the next control tick. Exclude the final partial interval.
    errors, turns = [], []
    for start, end in zip(ticks, ticks[1:]):
        left = start["goal_L"] - end["measured_L"]
        right = start["goal_R"] - end["measured_R"]
        errors.extend((abs(left), abs(right)))
        turns.append(abs(right-left))
    return dict(windows=len(turns), mean_abs_error=round(mean(errors), 3),
                mean_abs_turn_error=round(mean(turns), 3))


def compare_models(trial, requests, stop_ms):
    """Keep the reference path and safety bounds fixed when varying air-model assumptions."""
    rows = []
    for tau, delay, fold in product(TAUS, DELAYS, FITS):
        row = dict(tau_ms=tau, delay_ms=delay*100, fold=fold)
        for mode in ("OFF", "P", "PI"):
            result, history = simulate(trial, requests, "arrive", mode, tau, delay, fold)
            assert result["reason"] == "outside_band" and result["stop_ms"] == stop_ms
            row[mode] = score(history)["mean_abs_error"]
        rows.append(row)
    return rows


def main(dest):
    if not __debug__:
        raise RuntimeError("Run without -O to keep replay checks enabled")
    dest.mkdir(parents=True, exist_ok=True)
    audit, history, outcomes, scores = [], [], [], []
    for case in (*ROUTES, "faults/duplicate", "faults/killed", "faults/reversal", "faults/rival", "faults/silent"):
        folder = SOURCE/case
        trial = events(folder)
        requests, rows = targets(trial, folder)
        runs = {}
        for mode in (("OFF", "P", "PI") if case in ROUTES else ("PI",)):
            result, ticks = simulate(trial, requests, case, mode)
            if case == "arrive":
                assert result["reason"] == "outside_band"
                assert result["stop_ms"] == next(r["ms"] for r in rows if not r["in_band"])
            else:
                assert result["reason"] == trial.closed
                assert result["stop_ms"] == (150 if case == "faults/silent" else trial.frames[-1].at)
            outcomes.append(result)
            runs[mode] = ticks
            history.extend(ticks)
        if case not in ROUTES:
            print(case, result["reason"], result["stop_ms"], "ms, final 0/0")
            continue
        for row in rows:
            row["before_stop"] = int(row["ms"] < result["stop_ms"])
        audit.extend(rows)
        assert len({tuple(r["ms"] for r in ticks) for ticks in runs.values()}) == 1
        for mode, ticks in runs.items():
            scores.append(dict(route=case, mode=mode, **score(ticks)))
        if case == "arrive":
            models = compare_models(trial, requests, result["stop_ms"])
            print("PI lower error than P", sum(r["PI"] < r["P"] for r in models), "/", len(models))
            write(dest/"models.csv", models)
        lost = sum(r["turn_lost_clipped"] for r in rows)
        scaled = sum(r["turn_lost_scaled"] for r in rows)
        print(case, len(rows), "commands, lost turns", lost, "vs", scaled,
              "below band", sum(1-r["in_band"] for r in rows),
              "first stop", result["stop_ms"], result["reason"])
    assert len(audit) == 337 and not any(r["turn_lost_scaled"] for r in audit)
    arrival = [r for r in audit if r["route"] == "arrive"]
    assert len(arrival) == 172 and sum(r["turn_lost_clipped"] for r in arrival) == 168
    assert sum(1 - r["in_band"] for r in arrival) == 71
    assert sum(r["before_stop"] for r in arrival) == 99
    write(dest/"targets.csv", audit)
    write(dest/"windows.csv", history)
    write(dest/"stops.csv", outcomes)
    write(dest/"scores.csv", scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    main(parser.parse_args().dest)
