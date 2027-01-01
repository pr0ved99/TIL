"""Saved ROOM-02 output gates as offline DV1 inputs. No ROS or device I/O."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path

from drive_converter import Identity, ros2_set
from ros2_drive import MM_PER_COUNT

LOG = Path(__file__).resolve().parents[3] / "assets/logs/sensor_design"
FOLDERS = {30: "2026-12-31_drive_goal30", 50: "2026-12-31_drive_goal60"}
MS = 1_000_000
ZERO = (0.,) * 6


@dataclass(frozen=True)
class Output:
    ns: int
    values: tuple
    result: bool = False


def read_run(radius, run, clock):
    """Match output *publications* to both recordings, preserving equal sim ticks."""
    if radius not in FOLDERS or clock not in ("sim_ns", "mono_ns") or run not in (1, 2, 3):
        raise ValueError("unknown recording or clock")
    root = LOG / FOLDERS[radius]
    hashes = {name: digest for digest, name in
              (line.split() for line in (root / "evidence.sha256").read_text().splitlines())}

    def read(name):
        key = f"run{run}/{name}.json"
        data = (root / key).read_bytes()
        if hashlib.sha256(data).hexdigest() != hashes[key]:
            raise ValueError(f"recording changed: {key}")
        return json.loads(data)

    events = [e for e in read("timeline") if e["kind"].startswith("out_")]
    command, gazebo = read("command"), read("gazebo_command")
    if not events or sum(e["kind"] == "out_result" for e in events) != 1:
        raise ValueError("missing or duplicate result")
    rows = []
    ended = False
    for e, pc, sim in zip(events, command, gazebo, strict=True):
        if e["value"] != pc[1:] or e["value"] != sim[1:]:
            raise ValueError("output differs from recorded command")
        if e["kind"] not in ("out_forward", "out_result", "out_hold", "out_blocked"):
            raise ValueError("unknown output gate event")
        if len(e["value"]) != 6:
            raise ValueError("expected six Twist components")
        if (ended or e["kind"] != "out_forward") and any(e["value"]):
            raise ValueError("nonzero output after gate closure")
        ended |= e["kind"] == "out_result"
        ns = e[clock] - events[0][clock]
        if type(ns) is not int or (rows and ns < rows[-1].ns):
            raise ValueError("recording clock reversed")
        rows.append(Output(ns, tuple(e["value"]), e["kind"] == "out_result"))
    return rows


def next_result(rows):
    return next(row.ns for row in rows if row.result)


def convert(row):
    """Use the production command envelope, rounding and common scaling."""
    target = ros2_set(Identity("ros2", 1, 1, 1), 1, 0, 0, row.values,
                      mm_per_count=MM_PER_COUNT)
    return target.left_cps, target.right_cps


def requested_peak(row):
    """Check for actual scaling before the final integer CPS rounding."""
    v, w = (int((Decimal(str(x))*1000).to_integral_value(rounding=ROUND_HALF_UP))
            for x in (row.values[0], row.values[5]))
    return (abs(v) + abs(w)*233/2000) / MM_PER_COUNT


class Playback:
    """One press in a synthetic clock domain. Never freshen or repeat a sample."""

    def __init__(self, rows):
        self.rows = rows
        self.index = 0
        self.ended = False

    def advance(self, elapsed_ns):
        # A result is a separate terminal event. A zero Twist alone is a pause.
        latest = None
        while not self.ended and self.index < len(self.rows):
            candidate = self.rows[self.index]
            if candidate.ns > elapsed_ns:
                break
            self.index += 1
            if candidate.result:
                self.ended = True
                return None
            latest = candidate
        return latest


def metrics(rows):
    """Integrate piecewise-constant targets only. Neither value is a measured pose."""
    goals = [convert(r) for r in rows]
    moving = [(r, g) for r, g in zip(rows, goals) if any(r.values)]
    if not moving:
        raise ValueError("missing motion")
    at_cap = sum(max(map(abs, g)) == 500 for _, g in moving)
    peaks = [requested_peak(r) for r, _ in moving]
    requested = converted = 0.
    for a, b, goal in zip(rows, rows[1:], goals):
        dt = (b.ns - a.ns) / 1e9
        requested += a.values[0] * 1000 * dt
        converted += sum(goal) / 2 * MM_PER_COUNT * dt
    return dict(records=len(rows), moving=len(moving), at_cap=at_cap,
                scaled=sum(p > 500 for p in peaks), peak_before_cap=round(max(peaks), 3),
                max_request_mm_s=max(r.values[0] for r in rows)*1000,
                max_converted_mm_s=round(max(sum(g) for g in goals)*MM_PER_COUNT/2, 3),
                distinct_pairs=len({g for _, g in moving}),
                turn_left=sum(l < r for _, (l, r) in moving),
                turn_right=sum(l > r for _, (l, r) in moving),
                first_zero_ms=next(r.ns for r in rows if not any(r.values)) / MS,
                result_ms=next_result(rows) / MS,
                request_mm=round(requested, 3), converted_mm=round(converted, 3))


def render(cases, output):
    """Collect one complete pytest run. Only tests that passed write a case."""
    import csv

    output.mkdir(parents=True, exist_ok=True)
    report, charts = [], []
    for clock in ("sim_ns", "mono_ns"):
        for radius in FOLDERS:
            for run in range(1, 4):
                data = json.loads((cases / f"{radius}-{run}-{clock}.json").read_text())
                rows = read_run(radius, run, clock)
                expected = dict(radius_mm=radius, run=run, clock=clock, **metrics(rows))
                if any(data[k] != v for k, v in expected.items()):
                    raise ValueError("case and source recording differ")
                seen = data.pop("seen")
                report.append(data)
                if clock == "sim_ns":
                    samples = []
                    for row in rows:
                        samples.append([row.ns / MS, round(row.values[0]*1000, 3),
                                        round(sum(convert(row))*MM_PER_COUNT/2, 3)])
                        if row.result:
                            break
                    charts.append(dict(**data, samples=samples, seen=seen))
    with (output / "results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=report[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(report)
    synthetic = json.loads((cases / "synthetic.json").read_text())
    (output / "synthetic.json").write_text(json.dumps(synthetic, indent=2) + "\n")
    template = Path(__file__).with_suffix(".html.in").read_text()
    html = template.replace("__CHARTS__", json.dumps(charts, separators=(",", ":")))
    (output / "compare.html").write_text(html)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path, help="fresh TMR_NAV2_REPLAY_DIR after pytest")
    parser.add_argument("output", type=Path, help="directory for report files")
    args = parser.parse_args()
    render(args.cases, args.output)
