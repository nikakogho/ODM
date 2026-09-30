import json
import unittest
from work import n10_electromagnetic_brake_screen as screen


class Tests(unittest.TestCase):
    def test_mass_ownership_and_feedback(self):
        d=json.loads(screen.inventory.PACKAGE.read_bytes());r=screen.assess(d)
        for row in r['rows']:
            self.assertAlmostEqual(row['equipment_with_two_catalogue_flanges_kg'],r['original_equipment_kg']-sum(r['removed_groups_kg'].values())+2*(row['manual_mass_kg']+row['flange_mass_kg']))
            self.assertFalse(row['mass_reduction']);self.assertIsNone(row['price'])
        vertical=[x for x in r['rows'] if x['angle_deg']==0.]
        self.assertEqual([x['catalogue_K2_static_screen'] for x in vertical],[False,False,True])
        self.assertLess(vertical[0]['static_one_line_torque_Nm'],vertical[-1]['static_one_line_torque_Nm'])

    def test_rotor_replacement_is_not_second_disc_and_no_design_promotion(self):
        d=json.loads(screen.inventory.PACKAGE.read_bytes());r=screen.assess(d)
        self.assertFalse(r['hardware_qualified'])
        for row in r['rows']:
            self.assertAlmostEqual(row['rotating_inertia_change_per_side_kg_m2'],row['rotor_J_kg_m2']-d['drum']['disc_spin_inertia_kg_m2'])
            self.assertFalse(row['rating_validated'])


if __name__=='__main__':unittest.main()
