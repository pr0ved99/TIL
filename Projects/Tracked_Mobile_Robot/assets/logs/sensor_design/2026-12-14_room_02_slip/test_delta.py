"""Regression cases for the offline turn-only estimator."""
import unittest
from unittest.mock import patch
import numpy as np
import scan_delta as model


class Matches(unittest.TestCase):
    def test_empty_and_single_wall(self):
        wall=np.column_stack([np.linspace(-2,2,400),np.ones(400)])
        for scene in (wall[:0],wall):
            self.assertIsNone(model.fit(scene,scene,np.zeros(2)))

    def test_time_and_turn(self):
        for dt,yaw in ((.4,0),(.4,.55),(.55,.1),(.31,.1)):
            self.assertIsNone(model.step(None,None,dt,np.zeros(3),np.array([0.,0.,yaw])))

    def test_reverse_disagreement(self):
        f=(np.array([.04,0.]),0.,.025,.01,.9)
        with patch.object(model,'fit',return_value=f):
            self.assertIsNone(model.step(np.eye(2),np.eye(2),.4,np.zeros(3),np.array([0.,0.,.1])))

    def replay(self,matches):
        n=len(matches)+model.SPAN
        with patch.object(model,'step',side_effect=matches):
            return model.corrections(np.arange(n)*.1,np.zeros((n,3)),[None]*n,6)

    def test_gaps_and_reversals_break_streak(self):
        x=np.array([.04,0.])
        self.assertFalse(self.replay([x]*5+[None]+[x]*5+[-x]*5).any())

    def test_no_lookahead_or_duplicate_count(self):
        v=[np.array([.04,0.])]*9
        out=self.replay(v)
        self.assertFalse(out[:9].any())
        np.testing.assert_allclose(out.sum(axis=0),v[0])
        for n in range(1,len(v)):
            np.testing.assert_array_equal(self.replay(v[:n]),out[:n+model.SPAN])


if __name__=='__main__':
    unittest.main()
