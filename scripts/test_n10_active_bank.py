import unittest
import numpy as np
from work import n10_active_bank as active,n10_arming_screen as screen


class Tests(unittest.TestCase):
    def test_full_state_rates_mass_and_energy_are_retained(self):
        p=screen.parameters(1e-7);a=active.Active(p);y=a.initial.copy()
        y[2:4]*=4.;y[4]=.4
        for i in p.active_calipers:
            y[5+8*i:7+8*i]*=3.;y[7+8*i]=.001;y[8+8*i]=.001
            y[p.air_size+3*i:p.air_size+3*i+2]=[.7,.2]
        z=a.compress(y);np.testing.assert_array_equal(a.expand(z),y)
        rate,meta=a.evaluate(z,a.controls,50.,[0.]*4)
        actual,_=active.bank.evaluate(p,y,a.controls,50.,[0.]*4)
        np.testing.assert_allclose(a.expand(rate,rate=True),actual,rtol=0.,atol=1e-8)
        self.assertEqual(active.bank.accounted(p,y,[0.]*4),active.bank.accounted(p,a.expand(z),[0.]*4))
        self.assertEqual(active.bank.mass_accounted(p,y),active.bank.mass_accounted(p,a.expand(z)))
        self.assertEqual(len(z),23)

    def test_all_asymmetric_or_changed_inactive_coordinates_rejected(self):
        p=screen.parameters(1e-7);a=active.Active(p)
        for index in (5+8,7+8,5+16,7+16,p.air_size+3,p.air_size+6):
            y=a.initial.copy();y[index]+=1e-6
            with self.subTest(index=index),self.assertRaises(ValueError):a.compress(y)
        z=a.compress(a.initial)
        with self.assertRaises(ValueError):a.evaluate(z,(active.bank.supply.gas.Control(),)*4,50.,[0.]*4)
        with self.assertRaises(ValueError):a.evaluate(z,a.controls,50.,[1.,0.,0.,0.])


if __name__=='__main__':unittest.main()
