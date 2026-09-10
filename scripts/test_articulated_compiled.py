import unittest
from dataclasses import replace
import numpy as np
from scripts import articulated_body as b,articulated_compiled as c


class CompiledBodyTests(unittest.TestCase):
    def test_reference_parity_for_multiple_tree_sizes_and_forces(self):
        rng=np.random.default_rng(451)
        for count in (1,2,4):
            m=b.Model(tuple(b.Segment(-1 if i==0 else (i-1)//2,10.+i,(2.,3.,2.),(0.,-.2,0.),(.1,.2,0.),0. if i==0 else 10.,0. if i==0 else 2.) for i in range(count)))
            q=rng.normal(0,.1,m.size);v=rng.normal(0,.1,m.size);force=rng.normal(0,1.,m.size);a=b.evaluate(m,q,v,force);z=c.evaluate(m,q,v,force)
            for key in z:np.testing.assert_allclose(a[key],z[key],atol=2e-11,rtol=2e-11)

    def test_invalid_state_or_force_rejected(self):
        m=b.Model((b.Segment(-1,10.,(2.,3.,2.)),));q=np.zeros(m.size)
        with self.assertRaises(ValueError):c.evaluate(m,q,q,np.zeros(1))
        q[3]=4.
        with self.assertRaises(ValueError):c.evaluate(m,q,np.zeros(m.size))

    def test_joined_acceleration_energy_and_momenta_match(self):
        from scripts import body_winding_join as join,test_body_environment_join as fixture
        m=fixture.EnvironmentJoinTests().model().mechanical;q,v=join.initial(m,stretch=1.001);v=np.linspace(-.01,.01,m.size)
        a=join.evaluate(m,q,v);z=join.evaluate(replace(m,backend='compiled'),q,v)
        for key in ('acceleration','mass','energy','heat_rate','momentum','angular_momentum'):np.testing.assert_allclose(a[key],z[key],atol=3e-10,rtol=2e-11)

    def test_all_drive_modes_match_reference_trajectory(self):
        from scripts import body_drive_join as drive,test_body_environment_join as fixture
        m=fixture.EnvironmentJoinTests().model();fast=replace(m,mechanical=replace(m.mechanical,backend='compiled'))
        for mode in ('free','clutch','brake','both'):
            s=drive.initial(m,mode=mode,stretch=1.001);t=s
            for _ in range(10):s=drive.step(m,s,1e-5,request=-1.);t=drive.step(fast,t,1e-5,request=-1.)
            for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(s,key),getattr(t,key),atol=2e-10,rtol=0.)
            self.assertAlmostEqual(drive.accounted(m,s),drive.accounted(fast,t),delta=1e-8)


if __name__=='__main__':unittest.main()
