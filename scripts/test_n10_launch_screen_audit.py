import copy
import json
import math
import unittest
from work import n10_launch_screen_audit as audit


class Tests(unittest.TestCase):
    def test_exact_slack_counterexample(self):
        result = audit.slack_ballistic_counterexample()
        self.assertTrue(result['old_sum_falsely_rejects'])
        self.assertAlmostEqual(result['initial_energy_J'], 100.)
        self.assertAlmostEqual(result['old_peak_sum_J'], 150.)
        self.assertLess(result['maximum_energy_error_J'], 1e-12)
        for row in result['rows']:
            self.assertGreaterEqual(row['slack_m'], 0.)
            self.assertAlmostEqual(row['paid_m']-row['height_m'], row['slack_m'])
            self.assertEqual(row['tension_N'], 0.)

    def test_scaled_counterexamples(self):
        for mass, rotor, speed in ((.8, 4.5, 13.), (2., .01, 3.), (10., 8., 20.)):
            result = audit.slack_ballistic_counterexample(mass, rotor, speed)
            self.assertLess(result['maximum_energy_error_J']/result['initial_energy_J'], 1e-14)
            self.assertAlmostEqual(result['rows'][-1]['height_m'], speed**2/(2*9.81))

    def test_input_rejection(self):
        for value in (True, 0., -1., float('inf'), float('nan')):
            with self.assertRaises(ValueError): audit.slack_ballistic_counterexample(speed=value)

    def test_package_ownership_and_open_input_rotor(self):
        doc = json.loads(audit.PACKAGE.read_text(encoding='utf-8'))
        result = audit.snapshot(doc)
        self.assertAlmostEqual(result['equipment_snapshot_kg'], sum(r['mass_kg'] for r in doc['components']))
        self.assertAlmostEqual(result['equipment_snapshot_kg'], 66.74300191040862)
        self.assertAlmostEqual(result['radius_m'], .0455)
        self.assertEqual(result['known_output_inertia_terms_kg_m2']['output_armature'], .00153)
        changed = copy.deepcopy(doc)
        changed['disconnect_inventory']['changes'][0]['input_inertia_kg_m2'] *= 100
        self.assertEqual(result['launch_coordinates'], audit.snapshot(changed)['launch_coordinates'])
        changed['components'].append(copy.deepcopy(changed['components'][0]))
        with self.assertRaises(ValueError): audit.snapshot(changed)

    def test_load_angle_sharing_and_no_feasibility_claim(self):
        result = audit.snapshot(json.loads(audit.PACKAGE.read_text(encoding='utf-8')))
        rows = result['supported_algebraic_load_coordinates']
        select = lambda a,n: next(r for r in rows if r['person_kg']==120 and r['angle_from_vertical_deg']==a and r['lines']==n)
        self.assertAlmostEqual(select(0.,1)['static_line_N'], select(60.,2)['static_line_N'])
        self.assertAlmostEqual(select(0.,1)['static_line_N'], (120+result['equipment_snapshot_kg'])*9.81)
        self.assertFalse(result['provisional_40kg_target_met'])
        self.assertIsNone(result['launch_feasible'])
        self.assertFalse(result['hardware_qualified'])
        for r in result['launch_coordinates']:
            self.assertEqual(r['separate_peak_max_J'], max(r['concurrent_kinetic_J'], r['projectile_8m_potential_J']))


if __name__ == '__main__':
    unittest.main()
