"""Regression checks on the transform and map provenance, using scratch copies."""
from pathlib import Path
import json
import shutil
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from audit28 import HERE, compose, trace, scene, read


class Comparison(unittest.TestCase):
    def test_origin_rotation(self):
        xy=compose(np.array([[1.,2.,np.pi/2]]),np.array([[2.,.5,-np.pi/2]]))
        np.testing.assert_allclose(xy,[[.5,4.,0.]],atol=1e-9)

    def test_original_obstacles_only(self):
        self.assertGreater(scene(),.23)

    def rejects(self,key,fn,trial='smooth_amcl1'):
        with TemporaryDirectory() as tmp:
            target=Path(tmp)/trial
            shutil.copytree(HERE/trial,target)
            p=target/(key+'.json')
            values=read(p)
            fn(values)
            p.write_text(json.dumps(values))
            with self.assertRaises(AssertionError):
                trace(target)

    def test_missing_scan(self):
        self.rejects('scans',lambda m:m.pop(70))

    def test_fictional_offset(self):
        self.rejects('poses',lambda m:m[8].__setitem__(1,m[8][1]+.015))

    def test_wrong_stamp(self):
        self.rejects('poses',lambda m:m[3].__setitem__(0,m[3][0]+.05))

    def test_no_tf(self):
        self.rejects('corrections',lambda m:m.clear())

    def test_baseline_interference(self):
        self.rejects('corrections',lambda m:m.append([1,1,0,0,0]),'smooth_wheel1')
