"""Compare only the archived samples with the current count and speed thresholds."""
import csv
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name('2026-12-14_sensor_link_33')))
from assess import collect, quiet_length, split


def observations():
    captures, _ = collect()
    with (HERE.with_name('2026-12-21_sensor_link_175') / 'pivots.csv').open() as f:
        for src in csv.DictReader(f):
            if int(src['duty_pm']) != 200:
                continue
            before, block = list(split(captures[src['run']]))[int(src['block'])-1]
            assert block[0].seq == int(src['first_tel']) and block[-1].seq == int(src['last_tel'])
            if any(r.count is None for r in [before[-1], *block]):
                continue
            assert quiet_length(before) >= 4
            signs = (-1, 1) if src['turn'] == 'A' else (1, -1)
            result = dict(run=src['run'], block=src['block'], turn=src['turn'], first_tel=block[0].seq,
                          at_tel='', observed_ms='', L='', R='', cps_L='', cps_R='', threshold='none')
            for r in block:
                assert r.pwm == tuple(200*s for s in signs)
                left, right = [s*(x-y) for s, x, y in zip(signs, r.count, before[-1].count)]
                assert min(left, right) >= 0
                hits = []
                if max(map(abs, r.cps)) >= 1000:
                    hits.append('speed')
                if abs(left-right) >= 100:
                    hits.append('skew')
                if max(left,right) >= 2100:
                    hits.append('travel')
                if hits:
                    result.update(at_tel=r.seq, observed_ms=r.ms-block[0].ms, L=left, R=right,
                                  cps_L=r.cps[0], cps_R=r.cps[1], threshold='+'.join(hits))
                    break
            yield result


if __name__ == '__main__':
    rows = list(observations())
    with (HERE / 'limits.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
