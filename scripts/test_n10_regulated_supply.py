import unittest
from dataclasses import replace
import numpy as np
from scripts import n10_regulated_supply as s


class Tests(unittest.TestCase):
    def test_mass_and_energy_port_identity_at_unequal_states(self):
        p=s.Parameters(count=2);y=s.initial(p);y[2:4]*=5;y[4]=.6;y[6]*=4;y[14]*=3;y[8]=.003;y[16]=-.002
        for fault in ('healthy','open','closed'):
            rates,meta=s.evaluate(p,y,[s.gas.Control(release=True),s.gas.Control(release=False)],fault)
            h=1e-7
            self.assertAlmostEqual((s.mass_accounted(p,y+h*rates)-s.mass_accounted(p,y-h*rates))/(2*h),0.,delta=1e-9)
            self.assertAlmostEqual((s.accounted(p,y+h*rates)-s.accounted(p,y-h*rates))/(2*h),0.,delta=1e-5)
    def test_one_tank_one_manifold_not_one_per_caliper(self):
        for n in (1,2,4):
            p=s.Parameters(count=n);y=s.initial(p);e=s.accounted(p,y);y[1]+=137.;y[3]+=37.
            self.assertAlmostEqual(s.accounted(p,y)-e,174.,delta=1e-9)
    def test_finite_depletion_and_fault_direction(self):
        p=s.Parameters(count=2);y=s.initial(p);y[4]=.5
        rates,_=s.evaluate(p,y,[s.gas.Control(release=True)]*2)
        self.assertLess(rates[0],0.);self.assertLess(rates[1],0.)
        self.assertGreater(s.evaluate(p,y,[s.gas.Control()]*2,'open')[0][4],0.)
        self.assertLess(s.evaluate(p,y,[s.gas.Control()]*2,'closed')[0][4],0.)
    def test_no_supply_energy_when_regulator_closed(self):
        p=s.Parameters();y=s.initial(p)
        rates,detail=s.evaluate(p,y,[s.gas.Control()]*p.count,'closed')
        self.assertEqual(detail['regulator_flow_kg_s'],0.);self.assertEqual(rates[0],0.)
    def test_invalid_ownership_rejected(self):
        with self.assertRaises(ValueError):s.Parameters(count=0)
        with self.assertRaises(ValueError):s.Parameters(caliper=s.gas.Parameters())


if __name__=='__main__':unittest.main()
