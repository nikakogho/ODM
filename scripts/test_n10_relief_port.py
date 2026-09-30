from dataclasses import replace
import unittest
import numpy as np
from scripts import n10_relief_port as port,n10_supply_relief as old


class Tests(unittest.TestCase):
    def test_exact_legacy_reference_port_parity(self):
        for fault in ('healthy','closed','open'):
            for multiplier in (1.,7.,9.):
                p=old.Parameters();y=old.initial(p);y[2:4]*=multiplier;y[-3]=.37
                controls=[old.supply.gas.Control()]*p.supply.count
                full,_=old.evaluate(p,y,controls,relief_fault=fault)
                base,_=old.supply.evaluate(p.supply,y[:-3],controls)
                rates,meta=port.evaluate(port.Parameters(),p.supply.caliper,y[-3:],y[2],y[3],fault)
                np.testing.assert_array_equal(rates,full[-3:])
                self.assertAlmostEqual(full[2]-base[2],meta['manifold_mass_rate_kg_s'],places=15)
                self.assertAlmostEqual(full[3]-base[3],meta['manifold_energy_rate_W'],places=10)

    def test_transfer_conserves_mass_enthalpy_not_reset(self):
        g=old.Parameters().supply.caliper;p=port.Parameters();state=np.array([.4,.01,20.]);before=state.copy()
        rates,meta=port.evaluate(p,g,state,.001,150.)
        self.assertEqual(rates[1]+meta['manifold_mass_rate_kg_s'],0.)
        self.assertEqual(rates[2]+meta['manifold_energy_rate_W'],0.)
        np.testing.assert_array_equal(state,before)
        self.assertGreater(rates[2],0.)

    def test_faults_and_initial_overtravel_are_finite_not_state_clamps(self):
        g=old.Parameters().supply.caliper;p=port.Parameters()
        for x in (-.01,1.01):
            rates,meta=port.evaluate(p,g,[x,0.,0.],.001,150.,'closed')
            self.assertAlmostEqual(rates[0],-x/p.time_constant_s)
            self.assertTrue(0<=meta['relief_opening']<=1)
        for bad in (0.,float('nan'),-1.):
            with self.assertRaises(ValueError):replace(p,area_m2=bad)
            with self.assertRaises(ValueError):port.evaluate(p,g,[0.,0.,0.],bad,150.)
        with self.assertRaises(ValueError):port.evaluate(p,g,[0.,0.],.001,150.)
        with self.assertRaises(ValueError):port.evaluate(p,g,[0.,0.,0.],.001,150.,'unknown')


if __name__=='__main__':unittest.main()
