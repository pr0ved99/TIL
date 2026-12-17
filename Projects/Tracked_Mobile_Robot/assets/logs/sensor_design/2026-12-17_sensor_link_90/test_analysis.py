"""Offline tests. No device I/O."""
import tempfile
import unittest
from pathlib import Path
from measure import read
from plateau import summarize

class CounterTests(unittest.TestCase):
    def samples(self, deltas, missing=None):
        lines = []
        l, r = 10, 4294967290
        for n, (dl, dr) in enumerate([(0,0),*deltas]):
            l = (l-dl)%65536
            r = (r+dr)%(2**32)
            if n != missing:
                lines.append(f"2026-12-17T21:33:30.{n*100:03d}+09:00 ENC,seq={n+1},t_ms={n*100},tim3={l},tim5={r}")
        with tempfile.TemporaryDirectory() as folder:
            f=Path(folder)/"sample.txt"
            f.write_text("\n".join(lines))
            return list(read(f))

    def test_direction_and_wrap(self):
        rows=self.samples([(20,30),(-20,-30),(0,0)])
        self.assertEqual([r[4:6] for r in rows],[(20,30),(-20,-30),(0,0)])

    def test_stable(self):
        run,=summarize(self.samples([(160,0),(598,0),(599,0),(602,0),(601,0),(140,0)]))
        self.assertTrue(run['plateau'])
        self.assertEqual(run['interior_mean_cps'],6000)
        self.assertEqual(run['max_abs_cps'],6020)

    def test_cannot_join_gaps(self):
        parts=summarize(self.samples([(0,500)]*8,missing=4))
        self.assertEqual(len(parts),2)
        self.assertFalse(any(r['plateau'] for r in parts))

    def test_ramp(self):
        run,=summarize(self.samples([(0,-k) for k in range(100,800,100)]))
        self.assertFalse(run['plateau'])
        self.assertEqual(run['direction'],'reverse')

    def test_short(self):
        run,=summarize(self.samples([(168,0),(658,0),(91,0)]))
        self.assertFalse(run['plateau'])
        self.assertEqual(run['direction'],'forward')

if __name__ == "__main__":
    unittest.main()
