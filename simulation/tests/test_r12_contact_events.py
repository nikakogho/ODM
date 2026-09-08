import random
import unittest
from simulation.src.odm_sim import r12_contact_events as m


class SimultaneousContactTests(unittest.TestCase):
    def test_partial_slip_capture_ends_in_exact_hold(self):
        d=m.prior.Drive(); s=m.prior.State(omega=(20.,0.,-5.))
        t=m.step(d,s,(.1,0,-.2),.1,brake_fraction=.1)
        self.assertEqual(t.omega,(0.,0.,0.))
        self.assertAlmostEqual(m.prior.energy(d,t)+t.clutch_heat+t.limiter_heat+t.brake_heat,m.prior.energy(d,s)+t.work,places=11)

    def test_random_semigroup_energy_and_momentum(self):
        rng=random.Random(1212); d=m.prior.Drive()
        for _ in range(500):
            s=m.prior.State(omega=tuple(rng.uniform(-20,20) for _ in range(3)))
            tau=tuple(rng.uniform(-3,3) for _ in range(3)); dt=10**rng.uniform(-4,-.5)
            kwargs={'clutch':rng.choice((True,False)),'limiter':rng.choice((True,False)),'brake_fraction':rng.random()}
            a=m.step(d,s,tau,dt,**kwargs); b=m.step(d,m.step(d,s,tau,dt/2,**kwargs),tau,dt/2,**kwargs)
            self.assertLess(max(abs(x-y) for x,y in zip(a.omega+a.angle,b.omega+b.angle)),1e-9)
            self.assertLess(abs(m.prior.energy(d,a)+a.clutch_heat+a.limiter_heat+a.brake_heat-m.prior.energy(d,s)-a.work),1e-8)
            self.assertLess(abs(sum(i*(x-y) for i,x,y in zip(d.inertias,a.omega,s.omega))-sum(tau)*dt-a.housing_impulse),1e-10)

    def test_open_rotors_are_not_projected(self):
        d=m.prior.Drive(); s=m.prior.State(omega=(1.,2.,3.))
        t=m.step(d,s,(0.,0.,0.),1.,clutch=False,limiter=False)
        self.assertEqual(t.omega,s.omega)


if __name__=='__main__': unittest.main()
