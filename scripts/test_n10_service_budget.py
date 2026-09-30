import unittest
from scripts.n10_service_budget import ceiling,validate


class Tests(unittest.TestCase):
    def test_legacy_and_duration_scaled_limits(self):
        self.assertEqual(ceiling(fresh_bank=True,initial_charge_s=.2,release_wait_s=1.),1800.)
        self.assertEqual(ceiling(fresh_bank=True,initial_charge_s=3.,release_wait_s=10.),5500.)
        self.assertEqual(ceiling(fresh_bank=False,initial_charge_s=3.,release_wait_s=10.),1800.)
        self.assertEqual(ceiling(fresh_bank=True,initial_charge_s=100.,release_wait_s=100.),6000.)
        self.assertEqual(validate(5400.,fresh_bank=True,initial_charge_s=3.,release_wait_s=10.),5500.)

    def test_invalid_budget_and_grid_are_rejected(self):
        for value in (0.,-1.,float('nan'),float('inf'),True,5500.01):
            with self.assertRaises(ValueError):validate(value,fresh_bank=True,initial_charge_s=3.,release_wait_s=10.)
        with self.assertRaises(ValueError):validate(5400.,fresh_bank=False,initial_charge_s=3.,release_wait_s=10.)
        with self.assertRaises(ValueError):ceiling(fresh_bank=True,initial_charge_s=.201,release_wait_s=1.)


if __name__=='__main__':unittest.main()
