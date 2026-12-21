"""Replay the 159 lifted A logs with only the left reverse PI base changed."""
import argparse
import csv
from io import StringIO
import json
from pathlib import Path
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.with_name("2026-12-21_sensor_link_161")
FIRST = HERE.with_name("2026-12-21_sensor_link_160")
sys.path.insert(0, str(PREVIOUS))
from analyze import audit  # Installs the same archived model and reader paths as run 161.
from ground119 import profiles, recover, require
from model import BASE, CAP, LEFT_REVERSE_OFFSET, SCALE, Proposal, update


def replay(path):
    recorded, timeline, _, _ = audit(path)
    positions = {v["ms"]: (v["left"], v["right"]) for v in timeline}
    _, reports = recover(json.loads(path.read_bytes()))
    original = changed = (0, 0)
    samples = []
    for count, (t, _, lc, rc, lp, rp) in enumerate(reports, 1):
        # audit() checks the 100 ms cadence, profile, encoders, signs and final stop.
        inputs = positions[t], (lc, rc), 100
        old, original = update("A", original, *inputs, Proposal())
        before = changed[0]
        new, changed = update("A", changed, *inputs, Proposal(offset=True))
        require(old == (lp, rp), f"{path.name} #{count} recorded PWM")
        require(new[1] == rp and original[1] == changed[1], "right side changed")

        # Cross-check the left channel in 0.001 per mille for exactly 100 ms.
        # Distinguish holding the integral from a rounded command of 100.
        require(before % 1000 == 0, "unexpected integral resolution")
        error = 400 + lc  # recorded left reverse CPS is negative
        previous = before // 1000
        tentative = min(12000, max(-10000, previous + 20 * error))
        base_p = 83098 + 100 * error
        hold = error > 0 and base_p + tentative >= 100000
        actual_i = previous if hold else tentative
        raw = base_p + actual_i
        require(changed[0] == actual_i * 1000 and raw >= 500, "left I")
        require(-new[0] == min(100, (raw + 500) // 1000), "left rounding")
        samples.append(dict(session=recorded["session"], report=count, ms=t,
                            left_cps=lc, right_cps=rc, old_left_pm=lp,
                            new_left_pm=new[0], right_pm=rp, gain_pm=lp-new[0],
                            old_i_pm=original[0]/SCALE, new_i_pm=changed[0]/SCALE,
                            hold_i=int(hold), raw_left_magnitude_pm=raw/1000))
    return recorded, samples


def summarize(recorded, samples):
    old = [-r["old_left_pm"] for r in samples]
    new = [-r["new_left_pm"] for r in samples]
    return dict(session=recorded["session"], reports=len(samples),
                measured_pi_gap_change=recorded["pi_gap_change"],
                old_mean_pm=round(mean(old), 3), new_mean_pm=round(mean(new), 3),
                old_peak_pm=max(old), new_peak_pm=max(new),
                old_cap=old.count(CAP), new_cap=new.count(CAP),
                right_cap=sum(s["right_pm"] == CAP for s in samples),
                old_i_limit=sum(s["old_i_pm"] == 12 for s in samples),
                new_i_limit=sum(s["new_i_pm"] == 12 for s in samples),
                file=recorded["file"])


def emit(name, rows, check):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if check:
        require((HERE / name).read_text() == out.getvalue(), f"stale {name}")
    else:
        (HERE / name).write_text(out.getvalue())


def main(check):
    require(profiles()[0][400] == BASE == 79098 and LEFT_REVERSE_OFFSET == 4000
            and CAP == 100, "unexpected settings")
    with (PREVIOUS / "summary.csv").open() as f:
        index = list(csv.DictReader(f))
    require([int(r["session"]) for r in index] == [1, *range(3, 12)], "session set")
    require(len({r["arm"] for r in index}) == 10, "duplicate trial")
    summary, samples = [], []
    for source in index:
        folder = FIRST if source["session"] == "1" else PREVIOUS
        measured, rows = replay(folder / source["file"])
        require({k: str(v) for k, v in measured.items()} == source, "run 161 mismatch")
        summary.append(summarize(measured, rows))
        samples.extend(rows)
    require(len(samples) == 470, "report count")
    emit("comparison.csv", summary, check)
    emit("replay.csv", samples, check)
    for key in ("old_left_pm", "new_left_pm", "right_pm"):
        values = [abs(s[key]) for s in samples]
        print(key, len(values), "mean", round(mean(values), 4),
              "peak", max(values), "at cap", values.count(CAP))
    print("extra left duty", {k: sum(s["gain_pm"] == k for s in samples)
                              for k in sorted({s["gain_pm"] for s in samples})})
    print("left I at +12", sum(s["old_i_limit"] for s in summary),
          "->", sum(s["new_i_limit"] for s in summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare without writing")
    main(parser.parse_args().check)
