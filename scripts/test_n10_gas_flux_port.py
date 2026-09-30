"""Independent open-mass conservation and failure tests, not runtime qualification."""
import unittest
import numpy as np
from work import n10_gas_flux_port as port


class Tests(unittest.TestCase):
    def test_random_mass_momentum_energy_and_galilean_frames(self):
        rng=np.random.default_rng(20260930)
        for _ in range(100):
            v,u,vi=rng.normal(size=(3,3))*[20.,100.,20.];mo,mi=rng.random(2)*.01;ho=mo*(1e5+.5*u@u);hi=mi*1e5
            for boost in (np.zeros(3),rng.normal(size=3)*200):
                vv=v+boost;r=port.evaluate(vv,outflow=mo,outgoing_relative=u,outgoing_enthalpy=ho,inflow=mi,incoming_velocity=vi+boost,incoming_enthalpy=hi)
                np.testing.assert_allclose(r['reaction_N']+r['mass_rate_kg_s']*vv+r['exported_momentum_N'],0.,atol=1e-13)
                kinetic=r['reaction_N']@vv+.5*r['mass_rate_kg_s']*(vv@vv)
                self.assertAlmostEqual(kinetic+r['gas_internal_energy_rate_W']+r['exported_energy_W'],0.,delta=1e-10)
                self.assertGreaterEqual(r['mixing_heat_W'],0.)

    def test_opposed_exhaust_cancels_force_not_mass_or_energy(self):
        v=np.array([3.,2.,1.]);a=port.evaluate(v,outflow=.001,outgoing_relative=(100.,0.,0.),outgoing_enthalpy=100.)
        b=port.evaluate(v,outflow=.001,outgoing_relative=(-100.,0.,0.),outgoing_enthalpy=100.)
        np.testing.assert_array_equal(a['reaction_N']+b['reaction_N'],np.zeros(3))
        self.assertEqual(a['mass_rate_kg_s']+b['mass_rate_kg_s'],-.002)
        self.assertAlmostEqual(a['exported_energy_W']+b['exported_energy_W'],200.+.001*(v@v))

    def test_intake_mixing_cannot_disappear(self):
        r=port.evaluate([10.,0.,0.],inflow=.01,incoming_enthalpy=1000.)
        np.testing.assert_allclose(r['reaction_N'],[-.1,0.,0.]);self.assertEqual(r['mixing_heat_W'],.5)
        self.assertEqual(r['gas_internal_energy_rate_W'],1000.5)

    def test_zero_flux_is_exact_and_invalid_energy_rejected(self):
        r=port.evaluate([4.,5.,6.]);self.assertEqual(r['exported_energy_W'],0.);np.testing.assert_array_equal(r['reaction_N'],np.zeros(3))
        for kwargs in (dict(outflow=-1),dict(outgoing_enthalpy=1.),dict(outflow=1.,outgoing_relative=(100.,0.,0.),outgoing_enthalpy=10.)):
            with self.assertRaises(ValueError):port.evaluate([0.,0.,0.],**kwargs)


if __name__=='__main__':unittest.main()
