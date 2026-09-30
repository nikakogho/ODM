from dataclasses import replace
import unittest
import numpy as np
from work import n10_closed_bank as closed,n10_wall_charging_screen as screen


class Tests(unittest.TestCase):
    def test_two_reservoir_independent_balance_and_stationary_subspace(self):
        p=screen.parameters(screen.CASES[3]);c=closed.Closed(p);g=p.supply.caliper
        rng=np.random.default_rng(42)
        for _ in range(30):
            y=c.initial.copy();y[4]=rng.uniform(.1,.9);y[2:4]*=rng.uniform(2,6);y[1]*=rng.uniform(.8,1.1);y[p.valve_end]=.2
            z=c.compress(y);rate,meta=c.evaluate(z,c.controls,50.,[0.]*4,'healthy');full,other=closed.bank.evaluate(p,y,c.controls,50.,[0.]*4)
            np.testing.assert_array_equal(rate,full[c.indices]);self.assertLess(max(abs(full[c.omitted])),1e-8)
            f=meta['regulator_flow_kg_s'];H=f*g.cp*y[1]/(y[0]*g.cv);wall=meta['gas_wall_heat_W']
            self.assertAlmostEqual(full[0],-f);self.assertAlmostEqual(full[1],-H+wall[0])
            self.assertAlmostEqual(full[2],f-meta['relief_flow_kg_s'])
            self.assertAlmostEqual(full[3],H-meta['relief_enthalpy_W']+wall[1],delta=1e-10)
            eps=1e-7
            self.assertAlmostEqual((closed.bank.accounted(p,c.expand(z+eps*rate),[0.]*4)-closed.bank.accounted(p,c.expand(z-eps*rate),[0.]*4))/(2*eps),0.,delta=1e-4)

    def test_changed_caliper_state_or_command_is_not_frozen(self):
        p=screen.parameters(screen.CASES[0]);c=closed.Closed(p);y=c.initial
        for index in c.omitted:
            bad=y.copy();bad[index]+=1e-10
            with self.subTest(index=index),self.assertRaises(ValueError):c.compress(bad)
        for command in (replace(c.controls[0],release=True),replace(c.controls[0],leakage_area=1e-8),replace(c.controls[0],exhaust_blocked=True)):
            with self.assertRaises(ValueError):c.evaluate(c.compress(y),(command,)*4,50.,[0.]*4,'healthy')
        with self.assertRaises(ValueError):c.evaluate(c.compress(y),c.controls,50.,[1.]*4,'healthy')


if __name__=='__main__':unittest.main()
