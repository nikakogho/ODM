import math
import random
import unittest
from simulation.src.odm_sim.r24_control import allocate, ControlWorld, e

class AllocationTests(unittest.TestCase):
    def test_symmetric(self):
        r=allocate((1.,1.),(-.3,.3),1600.,0.,2000.)
        self.assertAlmostEqual(r['left'],800.); self.assertAlmostEqual(r['right'],800.)
    def test_asymmetric(self):
        r=allocate((1.,1.),(-.2,.4),1500.,0.,2000.)
        self.assertAlmostEqual(r['left'],1000.); self.assertAlmostEqual(r['right'],500.)
    def test_unachievable_moment_exposed(self):
        r=allocate((1.,1.),(.2,.4),1500.,-100.,2000.)
        self.assertFalse(r['moment_feasible']); self.assertAlmostEqual(r['force_residual_n'],0.)
    def test_impossible_force_rejected(self):
        with self.assertRaises(ValueError): allocate((.5,.5),(-1.,1.),3000.,0.,1000.)
    def test_degenerate_moment(self):
        r=allocate((1.,1.),(.2,.2),1500.,300.,2000.)
        self.assertTrue(r['moment_feasible'])
    def test_invalid(self):
        for v in (float('nan'),float('inf'),-1.,0.):
            with self.subTest(v=v),self.assertRaises(ValueError): allocate((v,1.),(-1.,1.),1000.,0.,2000.)
    def test_random_known_solution_2000(self):
        rng=random.Random(24)
        for _ in range(2000):
            a,b=rng.uniform(.1,1),rng.uniform(.1,1)
            c,d=-rng.uniform(.01,1),rng.uniform(.01,1)
            l,r=rng.uniform(0,2000),rng.uniform(0,2000)
            solved=allocate((a,b),(c,d),a*l+b*r,c*l+d*r,2000.)
            self.assertAlmostEqual(solved['left'],l,places=8)
            self.assertAlmostEqual(solved['right'],r,places=8)
            self.assertTrue(solved['moment_feasible'])

class ControllerRestartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=e.prior
        cls.d,cls.x,cls.eyes,_=p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
        cls.case=p.ascent.Case('r24-restart')
    def test_restart_on_before_after_moving_controller_tick(self):
        for tick in (3999,4000,4001):
            with self.subTest(tick=tick):
                a=ControlWorld(self.d,self.case,self.x,self.eyes); a.advance(tick)
                b=ControlWorld.restore(self.d,self.case,self.eyes,a.snapshot())
                a.advance(43); b.advance(43)
                self.assertEqual(a.snapshot(),b.snapshot())

if __name__=='__main__': unittest.main()
