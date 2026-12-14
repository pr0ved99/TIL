"""Offline tests. No live topic, action or simulator."""
from math import nan, inf
import unittest

from output_gate import OutputGate, ZERO
from audit import HERE, OLD, read, clocks

MOVE = (.1, 0., 0., 0., 0., -.02)


class Policy(unittest.TestCase):
    def setUp(self):
        self.out = []
        self.gate = OutputGate(lambda vector, reason: self.out.append(vector))

    def test_wait_for_acceptance(self):
        self.gate.receive(MOVE)
        self.gate.heartbeat()
        self.assertFalse(self.out)
        self.gate.accepted()
        self.gate.receive(MOVE)
        self.assertEqual(self.out, [MOVE])

    def test_cancel_before_acceptance(self):
        self.gate.stop('cancel')
        self.assertRaises(RuntimeError, self.gate.accepted)
        self.gate.receive(MOVE)
        self.assertEqual(self.out, [ZERO, ZERO])

    def test_missing_ack_with_late_commands(self):
        self.gate.accepted()
        self.gate.receive(MOVE)
        self.gate.stop('cancel')
        for _ in range(100):
            self.gate.heartbeat()
            self.gate.receive(MOVE)
        self.assertEqual(self.out, [MOVE]+[ZERO]*201)
        self.assertRaises(RuntimeError, self.gate.accepted)

    def test_repeated_stop_and_result(self):
        self.gate.accepted()
        for reason in ('cancel','cancel','result'):
            self.gate.stop(reason)
            self.gate.receive(MOVE)
        self.assertEqual(self.gate.reason, 'cancel')
        self.assertEqual(self.out, [ZERO]*6)

    def test_invalid_latches(self):
        for value in ((nan,*MOVE[1:]),(*MOVE[:-1],inf),(.101,*MOVE[1:]),
                      (*MOVE[:-1],-.391),(.1,.01,*MOVE[2:]),MOVE[:5]):
            out=[]
            gate=OutputGate(lambda v,r:out.append(v))
            gate.accepted()
            gate.receive(value)
            gate.receive(MOVE)
            self.assertEqual(out,[ZERO,ZERO])
            self.assertEqual(gate.reason,'invalid')

    def test_send_failure_does_not_reopen(self):
        def broken(v, reason):
            if reason=='cancel':
                raise OSError('simulated transport failure')
            self.out.append(v)
        gate=OutputGate(broken)
        gate.accepted()
        self.assertRaises(OSError,gate.stop,'cancel')
        gate.receive(MOVE)
        self.assertEqual(self.out,[ZERO])

    def test_replay_29(self):
        base=OLD/'room_cancel'
        cut=read(base/'run.json')['events']['cancel']
        records=read(base/'command.json')
        self.gate.accepted()
        before=[v for t,*v in records if t<cut]
        after=[v for t,*v in records if t>=cut]
        self.assertEqual(sum(any(v) for v in after),1)
        for v in before: self.gate.receive(v)
        self.gate.stop('cancel')
        for v in after: self.gate.receive(v)
        self.assertEqual(self.out,[tuple(x) for x in before]+[ZERO]*(len(after)+1))

    def test_source_ordering(self):
        # The two real extra samples came from different controller cycles.
        for name,before in [('phase30',True),('phase22',False)]:
            rows=read(HERE/name/'timeline.json')
            cut=next(r for r in rows if r['kind']=='cancel')
            extra,=[r for r in rows if r['kind']=='smooth' and r['mono_ns']>cut['mono_ns'] and any(r['value'])]
            prior=[r for r in rows if r['kind']=='raw' and r['source_ns']<=extra['source_ns']][-1]
            self.assertEqual(prior['value'][-1],extra['value'][-1])
            self.assertAlmostEqual(prior['value'][0],extra['value'][0])
            self.assertGreater(extra['source_ns'],cut['system_ns'])
            self.assertEqual(prior['source_ns']<cut['system_ns'],before)

    def test_every_boundary_in_arrival(self):
        seq=[tuple(row[1:]) for row in read(HERE/'arrival/smooth.json')]
        self.assertTrue(any(any(v) for v in seq))
        for i in range(len(seq)+1):
            out=[]
            gate=OutputGate(lambda v,r:out.append(v))
            gate.accepted()
            for v in seq[:i]: gate.receive(v)
            gate.stop('cancel')
            for v in seq[i:]: gate.receive(v)
            self.assertEqual(out,seq[:i]+[ZERO]*(len(seq)+1-i))


class Evidence(unittest.TestCase):
    def setUp(self):
        folder=HERE/'phase30'
        self.rows=read(folder/'timeline.json')
        self.gz=read(folder/'gazebo_command.json')
        self.run=read(folder/'run.json')
        self.cut=next(r for r in self.rows if r['kind']=='cancel')
        clocks(self.rows,self.gz,self.run)

    def reject(self):
        self.assertRaises(AssertionError,clocks,self.rows,self.gz,self.run)

    def test_loss_after_bridge(self):
        self.gz.pop()
        self.reject()

    def test_stale_after_cancel_even_in_same_tick(self):
        row=next(r for r in self.rows if r['kind']=='out_cancel')
        self.assertEqual(row['sim_ns'],self.cut['sim_ns'])
        row['value'][0]=.1
        self.reject()

    def test_bypass(self):
        pending=next(i for i,r in enumerate(self.rows)
                     if r['kind']=='smooth' and r['mono_ns']>self.cut['mono_ns'] and any(r['value']))
        forwarded=self.rows[pending+1]
        ix=[r for r in self.rows if r['kind'].startswith('out_')].index(forwarded)
        # A real bypass can leave the publisher and both observers consistent.
        forwarded['value']=self.rows[pending]['value']
        [r for r in self.rows if r['kind']=='final'][ix]['value']=forwarded['value']
        self.gz[ix][1:]=forwarded['value']
        self.reject()

    def test_missing_delayed_test(self):
        self.rows=[r for r in self.rows if r['kind']!='test_delayed']
        self.reject()

    def test_previously_published_delivered_late(self):
        prev=[r for r in self.gz if r[0]<self.cut['mono_ns']][-1]
        self.assertGreater(prev[1],.03)
        prev[0]=self.cut['mono_ns']+1
        self.reject()


if __name__=='__main__':
    unittest.main()
