from dataclasses import replace
import unittest
import numpy as np
from scripts import n10_actuated_supply as a


class Tests(unittest.TestCase):
    def test_closed_initial_valve_rejects_instantaneous_air_flow(self):
        p=a.Parameters();y=a.initial(p);y[2:4]*=7;controls=[a.supply.gas.Control(release=True)]*p.supply.count
        rate,meta=a.evaluate(p,y,controls)
        self.assertTrue(all(c['supply_flow_kg_s']==0. for c in meta['calipers']))
        self.assertGreater(rate[6+8*p.supply.count],0.);self.assertGreater(meta['pilot_power_W'],0.);self.assertLess(rate[-3],0.)

    def test_settled_valves_reproduce_air_law_exactly(self):
        p=a.Parameters();y=a.initial(p);n=6+8*p.supply.count;y[n:n+3*p.supply.count]=np.tile([1.,0.,0.],p.supply.count);y[2:4]*=5
        controls=[a.supply.gas.Control(release=True)]*p.supply.count
        actual,_=a.evaluate(p,y,controls);expected,_=a.supply.evaluate(p.supply,y[:n],controls)
        np.testing.assert_array_equal(actual[:n],expected)

    def test_total_finite_bus_energy_and_mass_identity(self):
        p=a.Parameters();y=a.initial(p);y[2:4]*=5;y[-3]-=.1;n=6+8*p.supply.count
        y[n:n+3*p.supply.count]=np.tile([.3,.6,7.],p.supply.count);controls=[a.supply.gas.Control(release=i%2==0) for i in range(p.supply.count)]
        rate,_=a.evaluate(p,y,controls);h=1e-5
        self.assertAlmostEqual((a.accounted(p,y+h*rate)-a.accounted(p,y-h*rate))/(2*h),0.,delta=1e-4)
        self.assertAlmostEqual((a.mass_accounted(p,y+h*rate)-a.mass_accounted(p,y-h*rate))/(2*h),0.,delta=1e-9)

    def test_disconnection_is_not_instantaneous_coil_or_state_reset(self):
        p=a.Parameters();y=a.initial(p);n=6+8*p.supply.count;y[n:n+3*p.supply.count]=np.tile([1.,0.,0.],p.supply.count);old=y.copy();controls=[a.supply.gas.Control(release=True)]*p.supply.count
        rate,meta=a.evaluate(p,y,controls,connected=False)
        self.assertEqual(meta['battery_current_A'],0.);self.assertGreater(meta['pilot_power_W'],0.);self.assertLess(rate[-3],0.);np.testing.assert_array_equal(y,old)
        off=[replace(c,powered=False) for c in controls];rate,meta=a.evaluate(p,y,off,connected=False)
        self.assertEqual(meta['pilot_power_W'],0.);self.assertLess(rate[n],0.);self.assertGreater(rate[n+1],0.)

    def test_single_battery_and_pilot_heat_ownership(self):
        p=a.Parameters();y=a.initial(p);before=a.accounted(p,y);n=6+8*p.supply.count;y[n+2]+=11.;y[-1]+=13.
        self.assertAlmostEqual(a.accounted(p,y)-before,24.,delta=1e-8)


if __name__=='__main__':unittest.main()
