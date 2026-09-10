import unittest
import numpy as np
from . import r11_fixed_contact_fixture as f


class ContactDynamicsTests(unittest.TestCase):
    def test_dynamic_contact_energy_momentum_and_heat(self):
        m=f.Model(cells=9,rho=.1);s=f.initial(4);r=f.evaluate(m,s);e=r['energy'];p=r['momentum'];h=r['angular_momentum']
        for _ in range(100):s=f.step(m,s,1e-5)
        end=f.evaluate(m,s)
        self.assertGreater(s.heat,0.)
        self.assertLess(abs(end['energy']+s.heat-e),1e-8)
        np.testing.assert_allclose(end['momentum'],p,atol=1e-12,rtol=0.)
        np.testing.assert_allclose(end['angular_momentum'],h,atol=1e-12,rtol=0.)

    def test_halved_step_preserves_contact_trajectory(self):
        m=f.Model(cells=9,rho=.1);a=f.initial(4);b=a
        for _ in range(20):a=f.step(m,a,2e-5)
        for _ in range(40):b=f.step(m,b,1e-5)
        np.testing.assert_allclose(a.positions,b.positions,atol=1e-10,rtol=0.)
        np.testing.assert_allclose(a.velocities,b.velocities,atol=1e-9,rtol=0.)
