import json
import math
import unittest
from simulation.src.odm_sim import r01_passive_world as m


def world(n=16,dt=.0001):
    def x(s): return 1.03*s+.001*math.sin(math.pi*s)
    def span(a,b):
        h=(b-a)/n
        return m.g.a.State(a,b,tuple((x(a+(i+1)*h)-x(a+i*h))/h for i in range(n)),(0.,)*n,x(a)-.516)
    return m.World.start(m.g.a.Material(),span(0,.5),span(.5,1),dt)


class PassiveWorldTests(unittest.TestCase):
    def test_restart_each_tick(self):
        a=world(); b=a
        for _ in range(100):
            a=a.advance(); b=m.World.restore(json.loads(json.dumps(b.snapshot()))).advance()
            self.assertEqual(a,b)

    def test_prior_driver_equivalence(self):
        w=world(); l=w.left; r=w.right
        for _ in range(200):
            common=m.g.a.face(w.material,(l.stretches[-1],l.velocities[-1]),(r.stretches[0],r.velocities[0]),0)
            l,r,_=m.g.step(w.material,l,r,dt=w.dt,new_cut=l.b-w.dt*common['velocity']/common['stretch'])
            w=w.advance()
            self.assertEqual((w.left,w.right),(l,r))

    def test_reversal_and_ledgers(self):
        w=world()
        for _ in range(1200): w=w.advance()
        self.assertGreaterEqual(w.reversals,2)
        self.assertLess(max(w.maximum_mass_error,w.maximum_energy_error,w.maximum_momentum_step_error,w.maximum_guide_gap,w.maximum_guide_power),1e-10)

    def test_guard_restart_preserves_event_and_state(self):
        for v,event in ((.2,'FEED_SPAN_LIMIT'),(-.2,'ACTIVE_SPAN_LIMIT')):
            l=m.g.a.State(0,.5,(1.03,)*16,(v,)*16,-.515)
            r=m.g.a.State(.5,1,(1.03,)*16,(v,)*16,0)
            w=m.World.start(m.g.a.Material(),l,r,.001,minimum_span=.4999)
            halted=w.advance(); self.assertEqual(halted.event,event); self.assertEqual(halted.tick,0)
            self.assertEqual((halted.left,halted.right),(l,r))
            self.assertEqual(m.World.restore(json.loads(json.dumps(halted.snapshot()))),halted)
            with self.assertRaises(m.g.a.EnergyError): halted.advance()

    def test_corruption_and_unknown_fields(self):
        s=world().snapshot(); s['payload']['world']['tick']=5
        with self.assertRaises(m.g.a.EnergyError): m.World.restore(s)
        s=world().snapshot(); s['unexpected']=0
        with self.assertRaises(m.g.a.EnergyError): m.World.restore(s)

    def test_cfl_failure_atomic(self):
        w=world(dt=1); old=w.snapshot()
        with self.assertRaises(m.g.a.EnergyError): w.advance()
        self.assertEqual(w.snapshot(),old)

    def test_invalid_metadata(self):
        for kw in ({'tick':True},{'reversals':-1},{'status':'RUNNING','event':'FEED_SPAN_LIMIT'}):
            with self.assertRaises(m.g.a.EnergyError): m.replace(world(),**kw)

    def test_independent_worlds_and_exact_clock(self):
        a=world(); b=world()
        for _ in range(100): a=a.advance()
        for _ in range(100): b=b.advance()
        self.assertEqual(a,b); self.assertEqual(a.time,100*a.dt)


if __name__=='__main__': unittest.main()
