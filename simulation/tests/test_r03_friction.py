import math
import random
import unittest
from simulation.src.odm_sim import r03_friction as m


class FrictionTests(unittest.TestCase):
    def test_capstan_limits(self):
        self.assertEqual(m.Wrap(mu_static=0,mu_kinetic=0).capacity(100),(0,0))
        self.assertEqual(m.Wrap().capacity(0),(0,0))
        a,b=m.Wrap().capacity(100)
        self.assertGreater(a,b)
        self.assertAlmostEqual(a,5*(math.exp(.3*math.pi)-1))

    def test_capture_to_stick(self):
        row=m.couple(1,1,2,0,0,0,2,1,2)
        self.assertEqual([s['mode'] for s in row['segments']],['SLIP','STICK'])
        self.assertAlmostEqual(row['w1'],1)
        self.assertAlmostEqual(row['w2'],1)
        self.assertAlmostEqual(row['heat'],1)

    def test_common_motion_static_transfer_no_heat(self):
        row=m.couple(1,2,3,3,1,0,2,1,1)
        self.assertEqual(row['heat'],0)
        self.assertAlmostEqual(row['w1'],10/3)
        self.assertAlmostEqual(row['energy_residual'],0)

    def test_breakaway_and_reversal(self):
        row=m.couple(1,1,1,0,-5,0,2,1,1)
        self.assertEqual(len(row['segments']),2)
        self.assertGreater(row['segments'][0]['friction'],0)
        self.assertLess(row['segments'][1]['friction'],0)
        self.assertLess(abs(row['energy_residual']),1e-12)

    def test_partition(self):
        a,b=m.adiabatic_heat(100,.3,10,20,20,20)
        self.assertAlmostEqual(10*(a-20)+20*(b-20),100)

    def test_random_passivity_and_subdivision(self):
        rng=random.Random(303)
        for _ in range(1000):
            i1,i2=[10**rng.uniform(-2,1) for _ in range(2)]
            w1,w2,t1,t2=[rng.uniform(-10,10) for _ in range(4)]
            static=rng.uniform(0,10); kinetic=static*rng.random(); dt=10**rng.uniform(-4,0)
            args=(i1,i2,w1,w2,t1,t2,static,kinetic)
            row=m.couple(*args,dt)
            self.assertGreaterEqual(row['heat'],0)
            self.assertLess(abs(row['energy_residual']),1e-9)
            self.assertLess(abs(row['momentum_residual']),1e-10)
            first=m.couple(*args,dt/2)
            second=m.couple(i1,i2,first['w1'],first['w2'],t1,t2,static,kinetic,dt/2)
            self.assertAlmostEqual(row['w1'],second['w1'],places=9)
            self.assertAlmostEqual(row['heat'],first['heat']+second['heat'],places=8)

    def test_reject_bad_parameters(self):
        for kw in ({'radius':0},{'mu_static':-1},{'mu_kinetic':1}):
            with self.assertRaises(m.EnergyError): m.Wrap(**kw)
        with self.assertRaises(m.EnergyError): m.couple(0,1,0,0,0,0,1,1,.1)
        with self.assertRaises(m.EnergyError): m.adiabatic_heat(1,2,1,1,20,20)


if __name__=='__main__': unittest.main()
