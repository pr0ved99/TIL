"""SENSOR-LINK-113. Pure PC reference for the forward ROOM-02 tail. No device I/O."""
import argparse
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path

from analyze_timing import route
from forward_pair import ForwardPI
from replay_forward import LOG, read, write

END = 5000
WARM_TARGET = (500, 500)
FIRST, LAST = 143, 172
TRACE = LOG/'2026-12-20_sensor_link_112/commands.csv'


@dataclass(frozen=True)
class Target:
    start: int
    number: int                 # 0 denotes preparation only
    left: int
    right: int

    @property
    def pair(self):
        return self.left, self.right


def profile():
    rows = route()
    saved = read(TRACE)
    if len(rows) != LAST or len(saved) != LAST or any(str(v) != r[k] for row, r in zip(rows, saved)
                                 for k, v in row.items()):
        raise ValueError('Archived ROOM-02 targets differ')
    if (rows[FIRST-2]['goal_L'], rows[FIRST-2]['goal_R']) != (383, 500):
        raise ValueError('Unexpected lead-in')
    origin = rows[-1]["until"] - END
    setup = [Target(0, 0, *WARM_TARGET)]
    # Only the synthetic lead-in has gradual steps. Stop at the preceding L target.
    setup += [Target(900+100*i, 0, max(383, 500-15*i), 500) for i in range(1, 9)]
    tail = [Target(r['ms']-origin, r['number'], r['goal_L'], r['goal_R'])
            for r in rows[FIRST-1:]]
    if not (tail[0].start == 2597 and len(tail) == 30 and
            all(230 <= v <= 500 for r in tail for v in r.pair)):
        raise ValueError('Unexpected duration or range')
    return tuple(setup+tail)


def at(plan, ms):
    """Select by elapsed encoder time. A stop is handled outside the PI loop."""
    if type(ms) is not int or ms < 0:
        raise ValueError('Invalid time')
    if ms >= END:
        return None
    return plan[bisect_right(plan, ms, key=lambda point: point.start)-1]


def example(plan, times, feedback=None, release=END):
    """Exercise the existing PC PI on synthetic inputs after the rolling handoff.

    A sample is the response to the preceding interval, never the new PWM.
    The default input equals the last requested goal. It is not a motor model.
    """
    if type(release) is not int or release < 0:
        raise ValueError('Invalid release time')
    pi = ForwardPI()
    previous = WARM_TARGET
    reports = []
    for ms in times:
        if ms >= min(END, release):
            break
        if ms < 300:
            raise ValueError('Before first allowed DRIVE')
        q = at(plan, ms)
        speed = previous if feedback is None else feedback(ms, previous)
        # The local table supplies a reference at each sample. No KEEP emulation.
        pi.receive(ms, ms, q.pair)
        output = pi.update(ms, speed)
        if pi.closed:
            return reports, pi
        reports.append(dict(n=len(reports)+1, ms=ms, source=q.number, goal_L=q.left, goal_R=q.right,
                            previous_L=previous[0], previous_R=previous[1],
                            synthetic_L=speed[0], synthetic_R=speed[1],
                            predicted_pm_L=output[0], predicted_pm_R=output[1]))
        previous = q.pair
    # A truncated input cannot demonstrate complete sampling through the end.
    if not reports and release >= END:
        pi.stop('no_feedback')
    elif reports:
        pi.poll(min(release, END, pi.sample + 121))  # first missing window
    pi.stop('released' if release < END else 'deadline')
    return reports, pi


def response(plan, reports):
    """Compare complete synthetic windows with the target active in that window.

    This assumes zero write delay. A real capture must also include activation
    times and independently verified stop evidence.
    """
    points = []
    for n, r in enumerate(reports, 1):
        q = at(plan, r['ms'])
        if (not q or r['ms'] < 300 or r['n'] != n or r['source'] != q.number or
                (r['goal_L'], r['goal_R']) != q.pair):
            raise ValueError('Unmatched target or sequence')
        if n == 1:
            continue
        old = reports[n-2]
        dt = r['ms']-old['ms']
        if not 100 <= dt <= 120:
            raise ValueError('Incomplete window')
        if old['source']:
            dl = r['synthetic_L']-old['goal_L']
            dr = r['synthetic_R']-old['goal_R']
            points.append(dict(start_ms=old['ms'], end_ms=r['ms'], source=old['source'],
                               error_L=dl, error_R=dr, error_L_minus_R=dl-dr))
    return points


def timing(plan, offset):
    if type(offset) is not int or not 0 <= offset < 100:
        raise ValueError('Offset must be within one period')
    samples = [(t, at(plan, t)) for t in range(300+offset, END, 100)]
    chosen = [(t, q) for t, q in samples if q.number]
    ids = {q.number for _, q in chosen}
    return dict(offset_ms=offset, reports=len(samples), selected=len(chosen),
                skipped=' '.join(str(i) for i in range(FIRST, LAST+1) if i not in ids),
                switched_ms=next(t for t, q in chosen if q.left > q.right),
                selected_169=int(169 in ids), selected_172=int(172 in ids),
                minimum_R=min(q.right for _, q in chosen),
                final_window_ms=END-chosen[-1][0])


def build(folder):
    plan = profile()
    table = [dict(ms=q.start, until_ms=following.start, source=q.number,
                  goal_L=q.left, goal_R=q.right)
             for q, following in zip(plan, (*plan[1:], Target(END, 0, 0, 0)))]
    offsets = [timing(plan, p) for p in range(100)]
    nominal, pi = example(plan, range(300, END, 100))
    assert pi.closed == 'deadline' and pi.pm == (0, 0)
    folder.mkdir(parents=True, exist_ok=True)
    write(folder/'schedule.csv', table)
    write(folder/'offsets.csv', offsets)
    write(folder/'synthetic.csv', nominal)
    windows = response(plan, nominal)
    write(folder/'windows.csv', windows)
    start = next(q.start for q in plan if q.number)
    summary = dict(route_ms=END-start, setup_ms=start,
                   nominal=offsets[0], nominal_complete_windows=len(windows),
                   offsets=Counter(p['selected'] for p in offsets),
                   offsets_selecting_169=sum(p['selected_169'] for p in offsets),
                   offsets_selecting_172=sum(p['selected_172'] for p in offsets),
                   switch_range_ms=[min(p['switched_ms'] for p in offsets),
                                    max(p['switched_ms'] for p in offsets)])
    (folder/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    return summary


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    print(json.dumps(build(parser.parse_args().output), indent=2))
