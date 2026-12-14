"""Unit tests and regression checks for the saved five runs, without a ROS node."""
import csv
import json
import unittest
import numpy as np
from records import MM, mapped, rot, HERE
from measure import align, sensors, twist, measure, pwm_audit
from candidate import ratio


class Signals(unittest.TestCase):
    def test_straight_and_turn_sign(self):
        t=np.arange(11)*.1
        e=np.zeros((len(t),11))
        e[:,0]=t
        e[:,5:7]=t[:,None]*[100,300]
        g=np.column_stack([t,np.linspace(.1,.3,11)])
        s=sensors(e,g,.05,.95)
        self.assertAlmostEqual(s['enc_v'],MM*200)
        self.assertAlmostEqual(s['enc_w'],MM*200/233)
        self.assertAlmostEqual(s['gyro_w'],.2)
        self.assertIsNone(sensors(e,g,.1,1.01))
        self.assertIsNone(sensors(e,np.delete(g,4,axis=0),.1,.8))
        self.assertIsNone(sensors(np.delete(e,2,axis=0),g,.1,.8))
        self.assertEqual(measure(e,g,np.array([.1,.2,.5]),[],0,2)[1],'scan_gap')

    def test_no_borrowed_motion(self):
        e=np.zeros((9,11))
        e[:,9]=np.arange(9)*100
        e[:6,1:5]=[100,-250,150,50]
        e[6:,1:5]=[100,0,144,150]
        e[:,5]=np.arange(9)
        audit=pwm_audit('test',e)
        self.assertEqual([r['flat_ms'] for r in audit],[0,500,0,200])

    def test_transform(self):
        # Asymmetric walls and a known moving-frame scan with no odometry prior.
        walls=np.array([[-1.,-.55],[1.6,-.55],[1.6,.85],[.8,.85],[.8,1.5],[-1.,1.5],[-1.,-.55]])
        a=np.concatenate([np.linspace(p,q,100,endpoint=False) for p,q in zip(walls,walls[1:])])
        for theta in (0.,.31,-.48):
            xy=np.array([.043,-.012])
            b=(a-xy)@rot(theta)
            result,why=align(a,b)
            self.assertEqual(why,'ok')
            np.testing.assert_allclose(result[0],xy,atol=.001)
            self.assertAlmostEqual(result[1],theta,places=3)
        self.assertIsNone(align(a[:80],a)[0])
        self.assertIsNone(align(a[:100],a[:100])[0])

    def test_arc(self):
        for w in (0,.4,-.4):
            xy=rot(w/2) @ [.04,-.01]*np.sinc(w/(2*np.pi))
            np.testing.assert_allclose(twist(xy,w,.5),[80,-20],atol=1e-7)

    def test_candidate(self):
        for v,w in ((0,0),(0,500),(0,-1),(100,0),(-100,0)):
            self.assertEqual(ratio(v,w,mapped(v,w)),mapped(v,w))
        for v,w,expected in ((60,390,(20,150)),(-60,-390,(-20,-150)),(100,-250,(150,82))):
            self.assertEqual(ratio(v,w,mapped(v,w)),expected)


class Evidence(unittest.TestCase):
    def test_matches_and_selection(self):
        report=json.loads((HERE/'metrics.json').read_text())
        self.assertEqual(sum(x['odom'] for x in report['runs'].values()),9333)
        self.assertEqual(sum(x['missing_acceleration'] for x in report['runs'].values()),9323)
        with (HERE/'windows.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),566)
        self.assertEqual(sum(r['why']=='ok' for r in rows),562)
        end={}
        for r in rows:
            key=r['run'],r['block']
            self.assertGreaterEqual(int(r['scan_i']),end.get(key,0))
            end[key]=int(r['scan_j'])
            self.assertEqual(r['why']=='ok',bool(r['lidar_v']))
        self.assertLess(report['modes']['W']['enc_v_median_abs_diff'],4)
        s=report['incident']
        self.assertTrue(270<s['lidar_chord_mm']<285 and -35<s['enc_center_mm']<-30)
        self.assertLess(abs(s['lidar_deg']-s['gyro_deg']),1.)
        self.assertTrue(all(p['lidar_v']>0>p['enc_v'] for p in s['parts']))

    def test_active_output(self):
        with (HERE/'pwm.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(max(int(r['flat_ms']) for r in rows if r['pwm']=='50'),2100)
        self.assertEqual(sum(int(r['opposite']) for r in rows),0)
        self.assertEqual(sum(int(r['steps']) for r in rows),5850)
        comp=json.loads((HERE/'comparison.json').read_text())
        self.assertEqual(comp['grid']['new']['opposite'],0)
        self.assertEqual(comp['grid']['new']['both_zero_moving'],4)
        self.assertEqual(comp['nav']['new']['pairs'],530)


if __name__=='__main__':
    unittest.main()
