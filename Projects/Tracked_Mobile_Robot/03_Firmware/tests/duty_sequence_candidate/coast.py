"""SENSOR-LINK-51. PC-only motion tails, with and without a quiet-window receipt."""
import argparse
from collections import Counter
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from check import MODES, build, trial, web
from observations import run as replay_capture


def exercise(w, chrome, proof):
    build(w, proof=proof)
    results = []

    def run(name, ms, outcome='PASS', *, mode='RESTART', sign=1, hi=2,
            chunk=64, reason=None, blocked=False):
        a = {}
        print('proof', int(proof), 'tail_ms', ms, end=' ')
        trial(w, chrome, name, outcome, mode, sign, 1, hi, 1, chunk,
              proof=proof, coast_ms=ms, audit=a)
        if reason:
            assert a['reason'] == reason, (name, a)
        values = [v for _, _, v in a['local']]
        if blocked:
            assert values == [sign, 0] and a['done'] is None, (name, a)
        if name == 'quiet_wrap':
            assert a['quiet'][0][1] > a['quiet'][0][2]
        if name == 'rolling' and ms >= 1600:
            zero = a['local'][1][1]
            assert a['faults'] == [((zero+2000) % 2**32, 7, 0)]
        results.append(dict(receipt=int(proof), case=name, mode=mode, direction=sign,
                            levels=hi, tail_ms=ms, expected=outcome, reason=a['reason'],
                            esp_points=len(a['points']), local_points=len(values) if proof else None,
                            quiet_reports=len(a['quiet']), plan_ms=a['elapsed']))

    if not proof:
        run('cps_only', 100, 'ABORTED', reason='point_mismatch')
        run('count_only', 200, 'ABORTED', reason='point_timeout')
        return results

    for mode in MODES:
        for sign in (1, -1):
            run('rolling', 100, mode=mode, sign=sign, hi=100)
    for ms in (0, 5, 20, 25, 200, 500, 1595):
        run('rolling', ms)
    for name in ('count_only', 'cps_only', 'rollback', 'quiet_wrap', 'poll20',
                 'left_only', 'right_only'):
        run(name, 100, sign=-1)
    run('fragment', 100, chunk=7)
    for ms in (1600, 2000):
        run('rolling', ms, 'ABORTED', reason='not_still', blocked=True)
    for name in ('quiet_duplicate', 'quiet_arm', 'quiet_index', 'quiet_since'):
        run(name, 100, 'ABORTED', reason='invalid_quiet', blocked=True)
    for name in ('quiet_missing', 'echo_missing', 'rebound'):
        run(name, 100, 'ABORTED', reason='model_guard', blocked=True)
    run('echo_bad', 100, 'ABORTED', reason='ack_mismatch', blocked=True)
    run('rest_release', 500, 'ABORTED', sign=-1, reason='released', blocked=True)
    run('no_restart', 100, 'ABORTED', sign=-1, reason='no_start')
    run('no_right', 100, 'ABORTED', reason='no_start')
    run('stall_right', 100, 'ABORTED', mode='UP', reason='stopped')
    run('tail_loss', 100, 'ABORTED', mode='UP', reason='motion_unknown')
    for name in ('stop_ack_lost', 'stop_tel_lost'):
        run(name, 100, 'UNCONFIRMED')
    return results


def main():
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path)
    out = parser.parse_args().out
    replay_capture(out)
    with TemporaryDirectory(prefix='tmr51-') as d:
        base = Path(d)
        with web.Chrome(base) as chrome:
            rows = []
            for proof in (False, True):
                w = base / ('receipt' if proof else 'legacy')
                w.mkdir()
                rows.extend(exercise(w, chrome, proof))
    counts = Counter(r['expected'] for r in rows if r['receipt'])
    assert len(rows)==40 and counts==dict(PASS=21, ABORTED=15, UNCONFIRMED=2)
    print('Verified 2 baseline reproductions +', sum(counts.values()), 'with receipt', dict(counts))
    if out:
        with (out / 'coast.csv').open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


if __name__ == '__main__':
    main()
