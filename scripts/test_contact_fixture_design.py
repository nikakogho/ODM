"""Independent mechanics checks for the unoccupied fixture specification."""
from copy import deepcopy
import json
import math
import unittest

from scripts.contact_fixture_design import CONFIG, ROOT, solve


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads(CONFIG.read_bytes())
        p = json.loads((ROOT/cls.config['equipment_mass_source']).read_bytes())
        cls.equipment = math.fsum(r['mass_kg'] for r in p['components'])

    def test_hand_solution_for_separate_person(self):
        # Equal horizontal components in upper/lower straps cancel pitch.
        # Each pair's vertical/horizontal ratios are 3.25 and 1.75.
        # Thus H=(person weight)/5 and back normal=2H.
        row = solve(self.config, 120., self.equipment)
        horizontal = 120.*9.80665/5
        self.assertAlmostEqual(row['loads']['seat_pair_N'], horizontal*math.sqrt(1+3.25**2))
        self.assertAlmostEqual(row['loads']['upper_pair_N'], horizontal*math.sqrt(1+1.75**2))
        self.assertAlmostEqual(row['loads']['back_normal_N'], 2*horizontal)
        self.assertTrue(row['admitted'])

    def test_whole_body_balance_independent_of_harness_solver(self):
        row = solve(self.config, 60., self.equipment)
        weight = (60+self.equipment)*9.80665
        line_length = math.sqrt(1.5**2+.285**2+.1975**2)
        self.assertAlmostEqual(row['loads']['line_each_N'], weight*line_length/3)
        self.assertAlmostEqual(row['wall_total_N'], weight*.285/1.5)
        com_z = (60*(-.45)+self.equipment*(-.65))/(60+self.equipment)
        expected_cop = (com_z+.57)*1.5/.285
        self.assertAlmostEqual(row['contact_y_local_m'], expected_cop)
        for residual in row['independent_residuals'].values():
            self.assertLess(max(map(abs, residual)), 1e-9)

    def test_feet_whole_body_balance_can_hide_negative_strap(self):
        row = solve(self.config, 60., self.equipment, 'feet_adjusted')
        self.assertTrue(row['equilibrium'])
        self.assertLess(row['loads']['seat_pair_N'], -40.)
        self.assertFalse(row['unilateral'])
        self.assertFalse(row['admitted'])

    def test_wrong_foot_height_fails_even_with_positive_forces(self):
        row = solve(self.config, 120., self.equipment, 'feet_fixed')
        self.assertGreater(min(row['loads'].values()), 0)
        self.assertFalse(row['equilibrium'])
        self.assertFalse(row['admitted'])

    def test_unreachable_contact_requires_tension_at_wall(self):
        c = deepcopy(self.config)
        c['roller_rows_y_m'] = [-1., -.5]
        row = solve(c, 120., self.equipment)
        self.assertTrue(row['equilibrium'])
        self.assertFalse(row['unilateral'])
        self.assertFalse(row['admitted'])

    def test_affine_mass_and_force_scaling(self):
        low = solve(self.config, 60., self.equipment)
        high = solve(self.config, 120., self.equipment)
        mid = solve(self.config, 90., self.equipment)
        double = solve(self.config, 120., 2*self.equipment)
        for key in low['loads']:
            self.assertAlmostEqual(mid['loads'][key], (low['loads'][key]+high['loads'][key])/2)
            self.assertAlmostEqual(double['loads'][key], 2*low['loads'][key])
        self.assertAlmostEqual(double['contact_y_local_m'], low['contact_y_local_m'])

    def test_rise_uses_fixed_anchors_and_does_not_mutate_input(self):
        before = deepcopy(self.config)
        row = solve(self.config, 120., self.equipment, rise_m=.05)
        self.assertEqual(self.config, before)
        self.assertAlmostEqual(row['wall_total_N'], (120+self.equipment)*9.80665*.285/1.45)
        self.assertTrue(row['admitted'])

    def test_invalid_gravity_or_geometry_rejected(self):
        for mass in (0, -1, math.nan):
            with self.assertRaises(ValueError):
                solve(self.config, mass, self.equipment)
        c = deepcopy(self.config)
        c['anchor_y_m'] = 0
        with self.assertRaises(ValueError):
            solve(c, 60, self.equipment)


if __name__ == '__main__':
    unittest.main()
