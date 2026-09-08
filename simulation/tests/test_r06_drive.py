import random
import unittest
from simulation.src.odm_sim import r06_drive as m


class DriveTests(unittest.TestCase):
    def test_disconnected_rotors_keep_energy(self):
        d=m.Drive(); s=m.State(omega=(10.,20.,30.))
        t=m.step(d,s,(0,0,0),.1,clutch=False,limiter=False)
        self.assertEqual(t.omega,s.omega); self.assertEqual(m.energy(d,t),m.energy(d,s))
        self.assertEqual(t.angle,(1.,2.,3.))

    def test_brake_only_stops_output(self):
        d=m.Drive(); s=m.State(omega=(10.,20.,30.))
        t=m.step(d,s,(0,0,0),1,clutch=False,limiter=False,brake_fraction=1)
        self.assertEqual(t.omega,(10.,20.,0.))
        self.assertAlmostEqual(t.brake_heat,4.5)
        self.assertAlmostEqual(t.housing_impulse,-.3)

    def test_open_clutch_no_teleport(self):
        d=m.Drive(); s=m.State(omega=(10.,0.,0.))
        t=m.step(d,s,(0,0,0),.001,clutch=False)
        self.assertEqual(t.omega[0],10)
        self.assertEqual(t.clutch_heat,0)

    def test_random_switches_conserve_and_remain_passive(self):
        rng=random.Random(606); d=m.Drive(); s=m.State(omega=(10.,-5.,3.)); initial=m.energy(d,s)
        impulse=0.
        for _ in range(2000):
            torque=tuple(rng.uniform(-1,1) for _ in range(3)); dt=rng.uniform(1e-5,.001)
            impulse+=sum(torque)*dt
            s=m.step(d,s,torque,dt,clutch=rng.choice((True,False)),limiter=rng.choice((True,False)),brake_fraction=rng.random())
            self.assertLess(abs(m.energy(d,s)+s.clutch_heat+s.limiter_heat+s.brake_heat-initial-s.work),1e-10)
        self.assertAlmostEqual(sum(i*(a-b) for i,a,b in zip(d.inertias,s.omega,(10.,-5.,3.))),impulse+s.housing_impulse,places=10)

    def test_limiter_slip_not_instant_lock(self):
        d=m.Drive(); s=m.State(omega=(0.,100.,0.))
        t=m.step(d,s,(0,0,0),.001,clutch=False)
        self.assertGreater(t.omega[1]-t.omega[2],0)
        self.assertGreater(t.limiter_heat,0)

    def test_reject_invalid(self):
        with self.assertRaises(m.EnergyError): m.Drive(inertias=(1,2))
        with self.assertRaises(m.EnergyError): m.step(m.Drive(),m.State(),(0,0,0),.1,brake_fraction=2)

    def test_common_hold_has_no_jitter_or_heat(self):
        d=m.Drive(); s=m.step(d,m.State(),(.2,0,0),1,brake_fraction=1)
        self.assertEqual(s.omega,(0,0,0))
        self.assertEqual(s.clutch_heat+s.limiter_heat+s.brake_heat,0)
        self.assertAlmostEqual(s.housing_impulse,-.2)


if __name__=='__main__': unittest.main()
