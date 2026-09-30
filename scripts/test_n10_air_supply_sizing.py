import unittest,math
from scripts import n10_air_supply_sizing as s


class Tests(unittest.TestCase):
    def test_isothermal_independent_pv_balance(self):
        self.assertAlmostEqual(s.capacity(.002,1400000.,735000.,1.),.002*(1400000.-735000.)/s.ATM,delta=1e-16)
    def test_adiabatic_independent_mass_temperature_balance(self):
        V=.002;p0=s.ATM+1400000.;p1=s.ATM+735000.;m0=p0*V/(s.R*s.T);T1=s.T*(p1/p0)**(2/7);m1=p1*V/(s.R*T1)
        expected=(m0-m1)*s.R*s.T/s.ATM
        self.assertAlmostEqual(s.capacity(V,1400000.,735000.),expected,delta=1e-16)
        self.assertLess(expected,s.capacity(V,1400000.,735000.,1.))
    def test_consumption_interpretations_remain_distinct(self):
        self.assertAlmostEqual(s.demand(4,'pressurized_volume')/s.demand(4,'free_air'),(s.ATM+675000.)/s.ATM)
        self.assertAlmostEqual(s.demand(4,'free_air'),2*s.demand(2,'free_air'))
    def test_no_unpriced_mass_claim_or_infinite_capacity(self):
        r=s.screen();self.assertFalse(r['hardware_qualified']);self.assertEqual(len(r['cases']),28)
        for row in r['cases']:
            self.assertGreater(row['subtotal_kg'],row['tank_dry_kg']+.35)
            self.assertLessEqual(row['complete_release_count_adiabatic'],row['complete_release_count_isothermal'])
    def test_invalid_physical_inputs_rejected(self):
        for args in ((0,14.,7.),(.001,7.,14.),(.001,14.,7.,.9)):
            with self.assertRaises(ValueError):s.capacity(*args)
        with self.assertRaises(ValueError):s.demand(0,'free_air')


if __name__=='__main__':unittest.main()
