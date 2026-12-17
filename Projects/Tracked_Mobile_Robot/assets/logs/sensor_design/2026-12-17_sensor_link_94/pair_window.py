"""Offline only. Compare signed encoder rates on a common board-time interval."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name('2026-12-17_sensor_link_90')))
from measure import read

DIRECTIONS = {'W': (1, 1), 'S': (-1, -1), 'A': (-1, 1), 'D': (1, -1)}


def check_continuity(rows):
    if not rows:
        raise ValueError("empty interval")
    for i, row in enumerate(rows):
        if not 95 <= row[3] <= 105:
            raise ValueError("invalid time step")
        if i and (row[1] != rows[i-1][1]+1 or row[2] != rows[i-1][2]+row[3]):
            raise ValueError("missing or repeated sample or reset")


def summarize(rows, key):
    """Input rows delimit a single candidate common run, including its edges."""
    check_continuity(rows)
    signs = DIRECTIONS[key]
    if any(row[4+i]*signs[i] <= 0 for row in rows for i in (0, 1)):
        raise ValueError("direction mismatch or interruption during overlap")
    # Discard both edges and choose the central 20 adjacent 100 ms intervals.
    if len(rows) < 22:
        raise ValueError("short overlap")
    offset = (len(rows)-20)//2
    window = rows[offset:offset+20]
    duration = sum(r[3] for r in window)
    info = dict(direction=key, start_ms=window[0][2]-window[0][3],
                end_ms=window[-1][2], duration_ms=duration)
    stable = True
    for i, side in enumerate(('left', 'right')):
        rates = [r[4+i]*1000/r[3] for r in window]
        mean = sum(r[4+i] for r in window)*1000/duration
        info[side+'_cps'] = round(mean, 3)
        info[side+'_peak_abs_cps'] = round(max(map(abs, rates)), 3)
        span = (max(rates)-min(rates))*100/abs(mean)
        info[side+'_span_pct'] = round(span, 3)
        stable &= span <= 5
    info['both_within_5pct_span'] = stable
    info['peak_common_floor_cps'] = round(max(
        min(abs(r[4]), abs(r[5]))*1000/r[3] for r in window), 3)
    return info


def staged(rows, key, lead):
    """Rows span the first track's motion through the end of joint motion, inclusive.
    The boundaries are supplied by the operator from the log, never inferred from
    PWM alone. Leading/trailing all-zero regions must be excluded.
    """
    check_continuity(rows)
    first, second = (0, 1) if lead == 'left' else (1, 0)
    if lead not in ('left', 'right'):
        raise ValueError("missing lead track")
    split = next((i for i,r in enumerate(rows) if r[4+second]), len(rows))
    if split < 2 or split == len(rows):
        raise ValueError("need distinct single-track and joint motion")
    if any(r[4+first]*DIRECTIONS[key][first] <= 0 for r in rows[:split]):
        raise ValueError("first track failed to keep moving in expected direction")
    # Link 90 used 100 CPS to distinguish a high-speed segment from tiny count changes.
    if any(abs(r[4+first])*1000 < 100*r[3] for r in rows[split-2:split]):
        raise ValueError("insufficient lead motion")
    if any(abs(r[4+j])*1000 < 100*r[3] for r in rows[split+1:-1] for j in (0, 1)):
        raise ValueError("low motion inside high-speed interval")
    return dict(lead=lead, lead_only_ms=sum(r[3] for r in rows[:split]),
                **summarize(rows[split:], key))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log', type=Path)
    cli.add_argument('key', choices=DIRECTIONS)
    cli.add_argument('lead', choices=['left', 'right'])
    cli.add_argument('first_seq', type=int)
    cli.add_argument('last_seq', type=int)
    args = cli.parse_args()
    rows = [row for row in read(args.log) if args.first_seq <= row[1] <= args.last_seq]
    if not rows or rows[0][1] != args.first_seq or rows[-1][1] != args.last_seq:
        cli.error("unavailable start or end of interval")
    try:
        result = staged(rows, args.key, args.lead)
    except ValueError as error:
        cli.error(str(error))
    print(json.dumps(result, indent=2))
