"""Recheck archived ground pivots against a reference speed, without running any device."""
import csv
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name('2026-12-14_sensor_link_33')))
from assess import assess, collect, split, SKIP_MS

REFERENCE_CPS = 1000   # SENSOR-LINK 173 build, not a new setpoint


def main():
    captures, _ = collect()
    results = []
    for run, history in captures.items():
        for number, (before, block) in enumerate(split(history), 1):
            left, right = [assess(run, number, before, block, i) for i in (0, 1)]
            if left['surface'] not in ('early', 'floor') or left['kind'] != 'spin':
                continue
            if left['entry'] != 'rest' or left['steady_n'] < 5:
                continue
            if abs(left['pwm']) not in (150, 200) or left['pwm'] != -right['pwm']:
                continue
            peaks = [max(abs(c) for c in row.cps) for row in block]
            first = next((row.ms - block[0].ms for row, v in zip(block, peaks) if v >= REFERENCE_CPS), None)
            results.append(dict(run=run, block=number, first_tel=block[0].seq, last_tel=block[-1].seq,
                                surface=left['surface'], turn='D' if left['pwm'] > 0 else 'A',
                                duty_pm=abs(left['pwm']), initial_L=left['initial_response'],
                                initial_R=right['initial_response'], late_L=left['steady'],
                                late_R=right['steady'], peak_abs_cps=max(peaks),
                                first_ge_1000_ms=first, ge_1000_in_first_500ms=int(first is not None and first <= SKIP_MS)))
    with (HERE / 'pivots.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)


if __name__ == '__main__':
    main()
