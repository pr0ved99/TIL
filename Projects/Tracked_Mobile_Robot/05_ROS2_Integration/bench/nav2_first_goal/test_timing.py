"""Verify command timing against archived decisions and an independent 1 ms reference."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from analyze_timing import PREVIOUS, SOURCE, analyze, read, route, select


class TimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = route()
        cls.stop = json.loads((SOURCE/'arrive/receiver.json').read_text())['stop_ms']
        cls.reference = [r for r in cls.rows for _ in range(r['duration'])]
        with TemporaryDirectory() as tmp:
            cls.summary = analyze(cls.rows, Path(tmp))
            cls.phases = read(Path(tmp)/'phases.csv')

    def test_issued_reference(self):
        self.assertEqual((len(self.rows), len(self.reference), self.stop), (172, 13850, 13850))
        self.assertEqual([r['number'] for r in self.rows if r['below280']],
                         [163, 164, 165, 167, 168, 169, 170, 172])
        self.assertEqual([r['goal_R'] for r in self.rows[167:170]], [243, 230, 249])
        self.assertEqual(self.summary['low_ms'], 630)
        self.assertLess(self.reference[11687]['goal_L'], self.reference[11687]['goal_R'])
        self.assertTrue(all(r['goal_L'] > r['goal_R'] for r in self.reference[11688:]))

    def test_against_103(self):
        old = read(PREVIOUS/'phases.csv')
        self.assertEqual(len(old), len(self.phases))
        for a, b in zip(old, self.phases):
            for k, v in [('phase_ms', 'phase_ms'), ('ticks', 'ticks'), ('low_ticks', 'low_ticks'),
                         ('min_R', 'min_latest_R'), ('applied_169', 'selected_169')]:
                self.assertEqual(a[k], b[v])

    def test_latest_ties_and_stop(self):
        for phase in range(100):
            ticks = select(self.rows, phase)
            self.assertEqual(ticks[-1]['until'], self.stop)
            self.assertEqual([t['number'] for t in ticks],
                             [r['number'] for r in self.reference[phase::100]])
            for t in ticks:
                self.assertLess(t['ms'], self.stop)
                self.assertLess(t['since_source_ms'], 150)
        self.assertEqual(next(t for t in select(self.rows, 41) if t['ms']==13541)['number'], 169)
        self.assertEqual(next(t for t in select(self.rows, 21) if t['ms']==13621)['number'], 170)
        self.assertEqual(select(self.rows, 50)[-1]['ms'], 13750)
        for offset in (-1, 100):
            with self.assertRaises(ValueError):
                select(self.rows, offset)

    def test_independent_millisecond_replay(self):
        # Saturate with a median, without using the production bisect or overlap functions.
        first = 11688
        for p, result in enumerate(self.phases):
            for mode in ('latest', 'step15'):
                cmd = None
                held = []
                for t in range(p, self.stop, 100):
                    ref = [self.reference[t]['goal_'+s] for s in 'LR']
                    if cmd is not None and mode == 'step15':
                        ref = [sorted((a-15, b, a+15))[1] for a, b in zip(cmd, ref)]
                    cmd = ref
                    held.extend([cmd]*max(0, min(t+100, self.stop)-max(first, t)))
                self.assertEqual(len(held), self.stop-first)
                self.assertEqual(sum(l < r for l, r in held), int(result[mode+'_lag_ms']))
                self.assertEqual(min(r for _, r in held), int(result['min_'+mode+'_R']))
                diffs = [(l-self.reference[t]['goal_L'], r-self.reference[t]['goal_R'])
                         for t, (l, r) in enumerate(held, first)]
                for key, value in [('L', sum(abs(x) for x, _ in diffs)),
                                   ('R', sum(abs(y) for _, y in diffs)),
                                   ('gap', sum(abs(x-y) for x, y in diffs))]:
                    self.assertEqual(round(value/len(diffs), 4), float(result[mode+'_mae_'+key]))
                self.assertAlmostEqual(sum(y for _, y in diffs)/1000, float(result[mode+'_net_R']))

    def test_turn_and_low_point(self):
        self.assertEqual(self.summary['ranges']['latest_lag_ms'], [0, 99])
        self.assertEqual(self.summary['ranges']['step15_lag_ms'], [239, 338])
        self.assertEqual(self.summary['histograms']['extra_ms'], {200:61, 300:39})
        self.assertEqual(self.summary['histograms']['min_latest_R'], {230:80, 243:20})
        self.assertEqual(self.summary['histograms']['min_step15_R'], {232:19, 236:23, 249:58})


if __name__ == '__main__':
    unittest.main()
