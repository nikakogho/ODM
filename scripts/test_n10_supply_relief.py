from dataclasses import replace
import unittest
import numpy as np
from scripts import n10_supply_relief as r


class Tests(unittest.TestCase):
    def test_exact_zero_opening_reproduces_original_rates(self):
        p=r.Parameters();y=r.initial(p);controls=[r.supply.gas.Control(release=True)]*p.supply.count
        a,_=r.evaluate(p,y,controls);b,_=r.supply.evaluate(p.supply,y[:-3],controls)
        np.testing.assert_array_equal(a[:-3],b)

    def test_relief_transfers_mass_and_enthalpy_once(self):
        p=r.Parameters();y=r.initial(p);y[2:4]*=8;y[-3]=.4
        controls=[r.supply.gas.Control()]*p.supply.count;rates,meta=r.evaluate(p,y,controls,'open')
        self.assertGreater(meta['relief_flow_kg_s'],0.)
        h=1e-7
        self.assertAlmostEqual((r.accounted(p,y+h*rates)-r.accounted(p,y-h*rates))/(2*h),0.,delta=1e-5)
        self.assertAlmostEqual((r.mass_accounted(p,y+h*rates)-r.mass_accounted(p,y-h*rates))/(2*h),0.,delta=1e-9)

    def test_finite_response_and_faults_do_not_reset_state(self):
        p=r.Parameters();y=r.initial(p);y[2:4]*=8;y[-3]=.3;original=y.copy();controls=[r.supply.gas.Control()]*p.supply.count
        rates,_=r.evaluate(p,y,controls,relief_fault='closed');self.assertLess(rates[-3],0.)
        rates,_=r.evaluate(p,y,controls,relief_fault='open');self.assertGreater(rates[-3],0.)
        np.testing.assert_array_equal(y,original)

    def test_export_energy_and_mass_stores_have_one_owner(self):
        p=r.Parameters();y=r.initial(p);before=r.accounted(p,y);mass=r.mass_accounted(p,y);y[-1]+=7.;y[-2]+=.001
        self.assertAlmostEqual(r.accounted(p,y)-before,7.);self.assertAlmostEqual(r.mass_accounted(p,y)-mass,.001)

    def test_invalid_parameters_and_state_fail(self):
        with self.assertRaises(ValueError):r.Parameters(time_constant_s=0.)
        with self.assertRaises(ValueError):r.Parameters(area_m2=float('nan'))
        p=r.Parameters()
        with self.assertRaises(ValueError):r.evaluate(p,r.initial(p)[:-1],[])


if __name__=='__main__':unittest.main()
