"""Negative controls for the archived results. Only temporary copies are changed."""
from pathlib import Path
import json
import shutil
from tempfile import TemporaryDirectory
import unittest
from verify import HERE, audit, read, validate_scene


class Stop(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)/'smooth_cancel'
        shutil.copytree(HERE/'smooth_cancel',self.folder)
        self.radius=validate_scene()[1]

    def fails(self,name,mutate):
        p=self.folder/(name+'.json')
        rows=read(p)
        mutate(rows)
        p.write_text(json.dumps(rows))
        with self.assertRaises(AssertionError):
            audit(self.folder,self.radius)

    def test_reference(self):
        self.assertEqual(audit(self.folder,self.radius)['cancel_to_still_sample_ms'],68)

    def test_missing_end(self):
        self.fails('odom',lambda o:o.__delitem__(slice(-90,None)))

    def test_wrong_id(self):
        self.fails('run',lambda r:r.update(cancel_matched=False))

    def test_restarted(self):
        self.fails('command',lambda c:c[-1].__setitem__(1,.03))

    def test_unbounded(self):
        self.fails('command',lambda c:c[4].__setitem__(1,.106))

    def test_world_drift(self):
        def slide(w):
            for v in w:
                if 7.6<v[0]<8.6:
                    v[1]+=.01
        self.fails('world',slide)

    def test_nonzero_yaw(self):
        self.fails('odom',lambda o:o[-25].__setitem__(-1,.2))
