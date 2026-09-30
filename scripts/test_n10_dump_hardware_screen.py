import unittest
from scripts import n10_dump_hardware_screen as a


class Tests(unittest.TestCase):
    def test_series_parallel_network_preserves_resistance_not_mass(self):
        one=a.screen(series=1,parallel=1);four=a.screen()
        self.assertEqual(one['equivalent_ohm'],four['equivalent_ohm'])
        self.assertEqual(one['switched_power_W'],four['switched_power_W'])
        self.assertFalse(one['below_600W_per_unit']);self.assertTrue(four['below_600W_per_unit'])
        self.assertEqual(four['per_unit_switched_power_W'],435.125)
        self.assertEqual(four['bare_resistor_mass_kg'],.332)

    def test_thermal_balance_and_hot_ambient(self):
        r=a.screen();p=r['average_power_W'];theta=r['best_case_shared_sink_thermal_resistance_K_W']
        self.assertAlmostEqual(25+p*theta+.112*p/4,155.)
        self.assertFalse(a.screen(ambient_C=150.)['steady_cooling_possible_in_ideal_interface_limit'])

    def test_invalid(self):
        for kw in (dict(series=True),dict(parallel=0),dict(bus_V=float('nan')),dict(ambient_C=155.)):
            with self.assertRaises(ValueError):a.screen(**kw)


if __name__=='__main__':unittest.main()
