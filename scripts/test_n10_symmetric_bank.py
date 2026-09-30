import unittest
from dataclasses import replace
import numpy as np
from work import n10_symmetric_bank as s,n10_wall_charging_screen as screen


class Tests(unittest.TestCase):
    def test_exact_lift_rates_and_energy_for_different_counts(self):
        for k in (1,2,4):
            p=screen.parameters(screen.CASES[2]);p=replace(p,supply=replace(p.supply,count=k),active_calipers=(0,),piston_axes_local=((0.,1.,0.),)*k)
            y=s.bank.initial(p,[0.]*k);y[2:4]*=4.;y[4]=.4;y[p.valve_end]=.2
            z=s.compress(p,y);np.testing.assert_array_equal(s.expand(p,z),y)
            for control in (s.bank.supply.gas.Control(),s.bank.supply.gas.Control(release=True)):
                c=(control,)*k;rate,meta=s.bank.evaluate(p,y,c,50.,[0.]*k);small,other=s.evaluate(p,z,c,50.,[0.]*k)
                np.testing.assert_array_equal(s.expand(p,small),rate)
                self.assertEqual(s.bank.accounted(p,y,[0.]*k),s.bank.accounted(p,s.expand(p,z),[0.]*k))
                for eps in (1e-6,1e-7):
                    self.assertAlmostEqual((s.bank.accounted(p,s.expand(p,z+eps*small),[0.]*k)-s.bank.accounted(p,s.expand(p,z-eps*small),[0.]*k))/(2*eps),meta['pilot_power_W'],delta=1e-4)

    def test_every_asymmetric_actuator_state_and_input_rejected(self):
        p=screen.parameters(screen.CASES[2]);y=s.bank.initial(p,[0.]*4);z=s.compress(p,y);c=(s.bank.supply.gas.Control(),)*4
        for i in range(1,4):
            for index in (*range(5+8*i,13+8*i),*range(p.air_size+3*i,p.air_size+3*i+3)):
                bad=y.copy();bad[index]+=1e-8
                with self.subTest(index=index),self.assertRaises(ValueError):s.compress(p,bad)
        with self.assertRaises(ValueError):s.evaluate(p,z,(replace(c[0],release=True),*c[1:]),50.,[0.]*4)
        with self.assertRaises(ValueError):s.evaluate(p,z,c,50.,[1.,0.,0.,0.])


if __name__=='__main__':unittest.main()
