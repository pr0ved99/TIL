"""Test the stop audit with copies of the captured simulation arrays."""
import unittest
import numpy as np
from validate import terminal,read,HERE


class Motion(unittest.TestCase):
    def load(self,folder):
        run=HERE/folder
        self.events=read(run/'run.json')['events']
        self.cmd,self.odom,self.world=(np.array(read(run/(k+'.json'))) for k in ('command','odom','world'))

    def setUp(self):
        self.load('room_cancel')

    def check(self):
        return terminal(self.cmd,self.odom,self.world,self.events,True)[1]

    def test_extra_command_even_when_stopped(self):
        result=self.check()
        self.assertFalse(result['no_post_request_motion_command'])
        self.assertEqual(result['post_request_command_ms'],[7.])
        self.assertEqual(result['cancel_to_zero_ms'],42.)
        self.assertEqual(result['cancel_to_still_sample_ms'],71.)
        self.load('cancel')
        self.assertTrue(self.check()['no_post_request_motion_command'])

    def test_no_zero(self):
        self.cmd=self.cmd[:np.flatnonzero(self.cmd[:,1])[-1]+1]
        self.assertRaises(AssertionError,self.check)

    def test_speed_cap(self):
        self.cmd[2,1]=.101
        self.assertRaises(AssertionError,self.check)

    def test_incomplete_observation(self):
        self.odom=self.odom[self.odom[:,0]<self.events['result']+1.]
        self.assertRaises(AssertionError,self.check)

    def test_drift(self):
        self.world[self.world[:,0]>self.events['result']+1.,1]+=.002
        self.assertRaises(AssertionError,self.check)


if __name__=='__main__':
    unittest.main()
