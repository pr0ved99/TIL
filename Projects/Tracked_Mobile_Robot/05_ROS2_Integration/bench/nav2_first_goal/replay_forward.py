"""SENSOR-LINK 103. Offline ROOM-02 replay, using saved bridge events only."""
import argparse
from bisect import bisect_right
from itertools import product
from math import isclose
from pathlib import Path
from statistics import mean

from forward_pair import ForwardPI, scale_targets
from pair_pi import ZERO, integer_goals, sign
from replay_pair_pi import (LOG, SOURCE, ROUTES, INPUT_EXPIRY_MS, MM_PER_COUNT,
                            track_targets, events, read, write, Track, TAUS, DELAYS)

CASES = (*ROUTES, "faults/duplicate", "faults/killed", "faults/reversal",
         "faults/rival", "faults/silent")
PERIOD = 100


def project(case, trial):
    source = read(SOURCE/case/"cps.csv") if case in ROUTES else None
    frames = trial.frames
    if source is not None:
        assert len(source) == len(frames)-1
    rows = []
    for i, (f, following) in enumerate(zip(frames, frames[1:])):
        raw = tuple(x / MM_PER_COUNT for x in track_targets(f.v, f.w))
        if source is not None:
            ref = source[i]
            assert (int(ref["host_ms"]), int(ref["sample"])) == (f.at, f.sample.number)
            for x, side in zip(raw, ("left", "right")):
                assert isclose(x, float(ref["ideal_"+side]), abs_tol=.000051)
        l, r = scale_targets(*raw)
        assert isclose(l*raw[1], r*raw[0], abs_tol=1e-8)
        gl, gr = integer_goals((l, r))
        assert sign(gl-gr) == sign(raw[0]-raw[1])
        rows.append(dict(case=case, number=i+1, sample=f.sample.number, ms=f.at,
                         stamp=f.sample.stamp_ms, until=following.at, duration=following.at-f.at,
                         raw_L=raw[0], raw_R=raw[1], scaled_L=l, scaled_R=r,
                         goal_L=gl, goal_R=gr, below280=int(min(l,r)<280),
                         clipped_straight=int(raw[0]!=raw[1] and min(raw)>=500)))
    return rows


def phases(rows):
    """Shift the 100 ms calculation clock through all 100 integer offsets."""
    timeline = [r["ms"] for r in rows]
    result = []
    for phase in range(PERIOD):
        # Latest available command at an exact tie. Never run at or after stop.
        chosen = [rows[bisect_right(timeline, t)-1]
                  for t in range(timeline[0]+phase, rows[-1]["until"], PERIOD)]
        result.append(dict(phase_ms=phase, ticks=len(chosen),
                           unique=len({r["number"] for r in chosen}),
                           low_ticks=sum(r["below280"] for r in chosen),
                           min_R=min(r["goal_R"] for r in chosen),
                           applied_169=int(any(r["number"]==169 for r in chosen))))
    return result


class Curve:
    """Least-squares nondecreasing fit to equally weighted, integer PWM points."""
    def __init__(self, data):
        pm = sorted(data)
        assert pm == list(range(pm[0], pm[-1]+1))
        blocks = []
        for x in pm:
            blocks.append([x])
            while len(blocks)>1 and mean(data[k] for k in blocks[-2]) > mean(data[k] for k in blocks[-1]):
                tail = blocks.pop()
                blocks[-1].extend(tail)
        self.values = {x: mean(data[k] for k in group) for group in blocks for x in group}

    def rate(self, pm):
        return self.values[pm]  # No extrapolation.


def curves():
    rows = read(LOG/"2026-12-16_sensor_link_65/pairs.csv")
    return {group: [Curve({int(r["duty_pm"]):float(r[side]) for r in rows
                           if r["group"]==group}) for side in "LR"]
            for group in ("bothF", "54F")}


def simulate(case, requests, model, end, reason, tau=150, delay=0):
    # Begin already rolling. Use the same state across models. At time zero
    # the last encoder estimate is 500/500 and the preceding output is 90/90.
    tracks = [Track(c, 500., 500, 90) for c in model]
    ctl = ForwardPI(INPUT_EXPIRY_MS)
    trace = []
    schedule = {r["ms"]: r for r in requests}
    assert len(schedule) == len(requests)
    start = min(schedule)
    last = None
    for now in range(start, end+1):
        if now==end:
            ctl.stop(reason)
        elif now in schedule:
            last = schedule[now]
            ctl.receive(now, last["stamp"], (last["scaled_L"],last["scaled_R"]))
        else:
            ctl.poll(now)
        if ctl.closed:
            break
        if (now-start) % PERIOD:
            continue
        if trace:
            for track, setting in zip(tracks, ctl.pm):
                track.advance(setting, tau, delay)
        speed = tuple(int(t.measured) for t in tracks)
        pm = ctl.update(now, speed)
        if ctl.closed:
            break
        valid = all(u in t.line.values for t, u in zip(tracks, pm))
        trace.append(dict(case=case, ms=now, number=last["number"],
                          goal_L=ctl.goals[0], goal_R=ctl.goals[1],
                          measured_L=speed[0], measured_R=speed[1],
                          next_L=pm[0], next_R=pm[1], in_model=int(valid)))
        if not valid:
            ctl.stop("outside_model")
            break
    assert ctl.closed and ctl.pm == ctl.integral == ZERO
    terminal = ctl.closed
    ctl.receive(end+1,end+1,(500,230))
    assert ctl.update(end+1,(500,230))==ZERO and ctl.closed==terminal
    errors = [(a["goal_L"]-b["measured_L"],a["goal_R"]-b["measured_R"])
              for a,b in zip(trace,trace[1:])]
    return dict(case=case, tau_ms=tau, delay_ms=delay*100, updates=len(trace), stop_ms=now, reason=terminal, source_stop=end,
                source_reason=reason, final_L=ctl.pm[0], final_R=ctl.pm[1],
                mae_L=round(mean(abs(x) for x,y in errors),2) if errors else None,
                mae_R=round(mean(abs(y) for x,y in errors),2) if errors else None), trace


def hold_profile(right, step):
    """47 PI updates on already moving tracks, as many as #102 recorded."""
    return [dict(number=i+1, ms=i*PERIOD, stamp=i*PERIOD, scaled_L=500,
                 scaled_R=max(right, 500-(i+1)*step)) for i in range(47)]


def compare_holds(dest, models):
    outcomes, history = [], []
    for target, step, name, tau, delay in product((320, 280, 230), (270, 30, 20, 15, 10),
                                                  models, TAUS, DELAYS):
        rows = hold_profile(target, step)
        label = dict(target_R=target, step=step, model=name)
        result, trace = simulate("hold", rows, models[name], len(rows)*PERIOD, "end", tau, delay)
        # Last 20 completed intervals, all after reaching the fixed setpoint.
        tail = trace[-20:] if result["reason"] == "end" else []
        if tail:
            assert len(tail)==20 and all(r["goal_R"] == target for r in trace[-21:])
        outcomes.append(dict(**label, tau_ms=tau, delay_ms=100*delay, reason=result["reason"],
                             stop_ms=result["stop_ms"], first_R=trace[0]["next_R"],
                             min_R_pm=min(r["next_R"] for r in trace),
                             tail_L=mean(r["measured_L"] for r in tail) if tail else None,
                             tail_R=mean(r["measured_R"] for r in tail) if tail else None,
                             final_L=result["final_L"], final_R=result["final_R"]))
        if tau==150 and not delay and step in (270, 15):
            history.extend(dict(**label, **r) for r in trace)
    write(dest/"holds.csv", outcomes)
    write(dest/"hold_trace.csv", history)


def main(dest):
    dest.mkdir(exist_ok=True, parents=True)
    models = curves()
    compare_holds(dest, models)
    all_targets, stops, history, scenarios = [], [], [], []
    for case in CASES:
        trial = events(SOURCE/case)
        end = trial.frames[-1].at
        rows = project(case,trial)
        all_targets.extend(rows)
        for name, model in models.items():
            outcome, trace = simulate(case,rows,model,end,trial.closed)
            stops.append(dict(model=name,**outcome))
            history.extend(dict(model=name,**r) for r in trace)
            print(name,case,outcome)
            if case!='arrive':
                assert outcome["reason"]==trial.closed
                assert outcome["stop_ms"]==(150 if case=="faults/silent" else trial.frames[-1].at)
        if case!='arrive':
            continue
        offsets = phases(rows)
        write(dest/"phases.csv", offsets)
        # Reproduce the first request even when the loop starts at a speed
        # observed in a different trial. Only the first PI calculation is valid
        # for such a counterfactual. The rest of that trace cannot be reused.
        first = []
        for row in read(LOG/"2026-12-18_sensor_link_102/intervals.csv"):
            if not 500 < int(row["elapsed_ms"]) <= 4500:
                continue
            measurement = tuple(int(float(row[s])) for s in "LR")
            for target in (230, 320, 485):
                ctrl = ForwardPI(INPUT_EXPIRY_MS)
                ctrl.receive(0, 0, (500, target))
                left, right = ctrl.update(0, measurement)
                assert not ctrl.closed
                first.append(dict(seq=row["seq"], L=measurement[0], R=measurement[1],
                                  goal_L=500, goal_R=target, pm_L=left, pm_R=right))
        assert len(first) == 120
        write(dest/"first_update.csv", first)
        for name, tau, delay in product(models,TAUS,DELAYS):
            outcome, trace = simulate(case,rows,models[name],end,trial.closed,tau,delay)
            scenarios.append(dict(model=name, **outcome))
        low = [r for r in rows if r["below280"]]
        assert len(rows)==172 and len(low)==8 and min(r["goal_R"] for r in rows)==230
        assert [r['number'] for r in low] == [int(r['command']) for r in
                read(LOG/"2026-12-18_sensor_link_101/below_280.csv")]
        assert sum(r['applied_169'] for r in offsets)==80
        print('time <280 ms',sum(r['duration'] for r in low),
              'lost turns if clipped',sum(r['clipped_straight'] for r in rows))
    write(dest/"targets.csv", all_targets)
    write(dest/"stops.csv", stops)
    write(dest/"trace.csv", history)
    write(dest/"scenarios.csv", scenarios)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest",type=Path)
    main(parser.parse_args().dest)
