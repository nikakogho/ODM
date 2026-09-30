from dataclasses import replace
import unittest
import numpy as np
from scripts import n10_caliper_bank as b,n10_actuated_supply as a


class Tests(unittest.TestCase):
    def test_identical_air_valves_without_duplicating_test_battery(self):
        p=b.Parameters();standalone=a.Parameters();y=a.initial(standalone);n=p.size;controls=[b.supply.gas.Control(release=True)]*4
        actual,meta=b.evaluate(p,y[:n],controls,y[-3],[0.]*4);expected,other=a.evaluate(standalone,y,controls)
        np.testing.assert_array_equal(actual,expected[:n]);self.assertEqual(meta['pilot_power_W'],other['pilot_power_W'])
        self.assertEqual(n,len(y)-3)

    def test_inactive_calipers_do_not_add_braking_torque(self):
        p=b.Parameters();y=b.initial(p,[0.]*4);one=b.supply.gas.contacts(p.supply.caliper,y[7],y[8])[0]
        self.assertAlmostEqual(b.capacity(p,y),2*one*p.friction_coefficient*p.braking_radius_m)
        y[7]=y[15]=.001;self.assertEqual(b.capacity(p,y),0.)
        self.assertGreater(b.capacity(replace(p,active_calipers=(2,3)),y),0.)

    def test_rotated_axes_gravity_energy_identity(self):
        p=b.Parameters();g=[-9.81,9.81,0.,2.];y=b.initial(p,g);y[2:4]*=5;y[8]=.01;y[16]=-.02
        controls=[b.supply.gas.Control(release=True)]*4;rate,meta=b.evaluate(p,y,controls,50.,g);h=1e-7
        derivative=(b.accounted(p,y+h*rate,g)-b.accounted(p,y-h*rate,g))/(2*h)
        self.assertAlmostEqual(derivative,meta['pilot_power_W'],delta=1e-5)
        self.assertAlmostEqual((b.mass_accounted(p,y+h*rate)-b.mass_accounted(p,y-h*rate))/(2*h),0.,delta=1e-9)

    def test_exports_exclude_all_positions_mass_and_openings(self):
        p=b.Parameters();indices=b.ledgers(p);self.assertEqual(len(indices),17);self.assertEqual(len(set(indices)),17)
        self.assertTrue(all(i not in indices for j in range(4) for i in (5+8*j,7+8*j,8+8*j,9+8*j,p.air_size+3*j,p.air_size+3*j+1)))

    def test_initial_gravity_balance_and_invalid_state(self):
        p=b.Parameters();g=[-9.81,9.81,0.,2.];y=b.initial(p,g);controls=[b.supply.gas.Control()]*4
        rate,_=b.evaluate(p,y,controls,50.,g)
        np.testing.assert_allclose(rate[[8,16,24,32]],0.,atol=1e-10)
        with self.assertRaises(ValueError):b.Parameters(active_calipers=(0,0))
        with self.assertRaises(ValueError):b.validate(p,y[:-1],controls)

    def test_pressure_margins_have_separate_inlet_and_every_chamber(self):
        p=b.Parameters();y=b.initial(p,[0.]*4);g=p.supply.caliper
        np.testing.assert_allclose(b.pressure_margins(p,y),p.maximum_gauge_pressure_Pa,rtol=0,atol=1e-9)
        y[6+8*2]*=10
        margins=b.pressure_margins(p,y);self.assertLess(margins[3],0.)
        self.assertTrue(all(margins[i]>0 for i in (0,1,2,4)))
        with self.assertRaises(ValueError):b.Parameters(maximum_gauge_pressure_Pa=-1.)


if __name__=='__main__':unittest.main()
