"""Read saved carpet/marble PI pivots only. No connection to either board."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '05_ROS2_Integration/bench/nav2_first_goal'))
from ground119 import recover


def compare():
    rows = []
    seen = set()
    for trial in (167, 172, 173, 177):
        archive = HERE.with_name(f'2026-12-21_sensor_link_{trial}')
        for p in sorted(archive.glob('ground119-*.json')):
            log = json.loads(p.read_bytes())
            if log['surface'] not in ('carpet', 'marble') or log['motion'] not in ('A', 'D'):
                continue
            meta, pi = recover(log)
            key = (meta['boot'], meta['session'], meta['selection'])
            if key in seen:
                raise ValueError(f'duplicate {key}')
            seen.add(key)
            # Only classify PI entry from an actual recovered drive report.
            # An absent report cannot identify which track moved or how far.
            rows.append(dict(trial=trial, ui=meta['ui'], floor=meta['surface'], turn=meta['motion'],
                             pm_L=meta['launch'][0], pm_R=meta['launch'][1],
                             power_attempt=meta.get('powerAttempt','unknown'),
                             pi_reports=len(pi), first_pi_ms=pi[0][1] if pi else '',
                             first_pi_pm_L=pi[0][4] if pi else '', first_pi_pm_R=pi[0][5] if pi else '',
                             result=meta['terminal'], reason=meta['reason'], sides=meta['sides'],
                             source=f'../{archive.name}/{p.name}'))
    return rows


if __name__ == '__main__':
    rows = compare()
    assert len(rows) == 7 and sum(bool(r['pi_reports']) for r in rows) == 1
    with (HERE / 'baseline.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
