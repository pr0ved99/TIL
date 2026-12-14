"""Offline policy and wire tests. No host transport is implemented here."""
import math
import unittest
from bridge import Trial, Sample, ZERO, convert, track_targets, mapped, incompatible
from replay import CASES,read,encode

FWD=(.1,0,0,0,0,0)
REV=(-.1,0,0,0,0,0)


def row(i,t,twist=FWD,g=1):
    return Sample(g,i,t,twist)


class Policy(unittest.TestCase):
    def setUp(self):
        self.client=Trial(1)
        self.client.tick(0,[row(1,0)])

    def stopped(self,why):
        self.assertEqual(self.client.closed,why)
        self.assertEqual(self.client.frames[-1].kind,'DISARM')
        self.assertIsNone(self.client.pending)
        count=len(self.client.frames)
        self.client.tick(1000,[row(3,1000)])
        self.assertEqual(len(self.client.frames),count)

    def test_units_and_rounding(self):
        for sign in [-1,1]:
            self.assertEqual(convert((sign*.0005,0,0,0,0,sign*.0095)),(sign,10*sign))
            self.assertEqual(convert((sign*.1,0,0,0,0,sign*.39)),(sign*100,sign*390))

    def test_axes_and_limits(self):
        for bad in [None,[0]*7,[0]*5,('0',0,0,0,0,0),(.10001,0,0,0,0,0),
                    (0,0,0,0,0,-.390001),(False,0,0,0,0,0),(10**500,0,0,0,0,0)]:
            self.assertRaises(ValueError,convert,bad)
        for i in range(6):
            for x in (math.inf,-math.inf,math.nan,.001):
                if i in (0,5) and x==.001: continue
                a=list(ZERO)
                a[i]=x
                self.assertRaises(ValueError,convert,a)

    def test_invalid_discards_previous(self):
        self.client.tick(45,[row(2,45)])
        self.client.tick(80,[row(3,80,(0,0,0,0,0,math.nan))])
        self.stopped('invalid')

    def test_kinematic_sign(self):
        for w in (-390,390):
            l,r=track_targets(0,w)
            self.assertEqual(l,-r)
            self.assertGreater(w*r,0)
            self.assertEqual(mapped(0,w),(-156,156) if w>0 else (156,-156))
        self.assertEqual(mapped(100,0),(144,150))
        self.assertEqual(mapped(-100,0),(-140,-150))

    def test_opposite_track(self):
        for v in (-60,60):
            for w in (-390,390):
                self.assertTrue(incompatible(v,w))
                self.client=Trial(1)
                self.client.tick(0,[row(1,0,(v/1000,0,0,0,0,w/1000))])
                self.stopped('opposite_track')

    def test_rounding_cannot_mask_a_direction_change(self):
        x=(.04549,0,0,0,0,.39)
        self.assertFalse(incompatible(*convert(x)))
        self.assertLess(mapped(*convert(x))[0],0)
        self.client.tick(4,[row(2,4,x)])
        self.stopped('opposite_track')

    def test_zero_and_sub_resolution_stop_immediately(self):
        for w,why in [(0.,'zero'),(.0001,'zero'),(.001,'below_resolution')]:
            self.setUp()
            self.client.tick(1,[row(2,1,(0,0,0,0,0,w))])
            self.assertEqual(self.client.frames[-1].at,1)
            self.stopped(why)

    def test_only_newest_and_no_refresh(self):
        self.client.tick(49,[row(2,49)])
        self.client.tick(79,[row(3,79,REV)])
        self.assertEqual(len(self.client.frames),1)
        self.client.tick(80)
        self.assertEqual(self.client.frames[-1].v,-100)
        self.client.tick(160)
        self.assertEqual(len(self.client.frames),2)

    def test_expiry_boundary(self):
        self.client.tick(149)
        self.assertIsNone(self.client.closed)
        self.client.tick(150,[row(2,150)])
        self.stopped('expired')

    def test_cancel_has_priority_at_due_slot(self):
        self.client.tick(44,[row(2,44)])
        self.client.tick(80,[row(3,80)],'cancel')
        self.assertEqual(len(self.client.frames),2)
        self.stopped('cancel')

    def test_no_session_reuse_after_loss(self):
        self.client.tick(2,stop='closed')
        self.client.tick(10,[row(2,10,g=2)])
        self.stopped('closed')
        self.client=Trial(2)
        self.client.tick(0,[row(1,0,g=1)])
        self.stopped('identity_or_age')

    def test_duplicate_future_wrong_generation(self):
        for sample in [row(1,40),row(2,43),row(2,-2),row(2,40,g=2)]:
            self.setUp()
            self.client.tick(40,[sample])
            self.stopped('identity_or_age')

    def test_out_of_order(self):
        self.client.tick(15,[row(2,12)])
        self.client.tick(30,[row(3,11)])
        self.stopped('identity_or_age')

    def test_clock_regression(self):
        self.client.tick(45)
        self.client.tick(44)
        self.stopped('clock')

    def test_ordinary_cmd_not_distance(self):
        self.client.tick(4,stop='cancel')
        ws=encode(self.client.frames)
        self.assertNotIn('distance_mm',ws)
        self.assertNotIn('timeout_ms',ws)
        self.assertIn('254 DISARM,boot_id=42,request_id=4',ws)

    def test_all_received_samples(self):
        for name in CASES:
            for r in read(name):
                if r['kind']=='final':
                    values=r['value']
                    self.assertFalse(incompatible(*convert(values)))
                    physical=track_targets(values[0]*1000,values[-1]*1000)
                    self.assertTrue(all(a*b>=0 for a,b in zip(physical,mapped(*convert(values)))))

    def test_cancel_every_boundary(self):
        rows=[r for r in read('arrival') if r['kind']=='final' and any(r['value'])]
        start=rows[0]['mono_ns']
        samples=[row(i+1,(r['mono_ns']-start)//1000000,tuple(r['value'])) for i,r in enumerate(rows)]
        for cut in range(len(samples)+1):
            trial=Trial(1)
            for i,s in enumerate(samples):
                trial.tick(s.stamp_ms,[s],'cancel' if i==cut else None)
            if cut==len(samples): trial.tick(samples[-1].stamp_ms+1,stop='cancel')
            self.assertEqual(trial.closed,'cancel')
            self.assertTrue(all(f.kind=='CMD' and f.sample.number<=cut for f in trial.frames[:-1]))
            self.assertEqual(trial.frames[-1].kind,'DISARM')


if __name__=='__main__':
    unittest.main()
