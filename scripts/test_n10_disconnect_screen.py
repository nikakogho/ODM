import copy
import json
import math
from pathlib import Path
import tempfile
import unittest
from scripts import n10_disconnect_screen as screen


CONFIG=Path('simulation/configs/n10-disconnect-comparators.json')


class DisconnectScreen(unittest.TestCase):
    def setUp(self):self.parts=json.loads(CONFIG.read_bytes())['candidates']

    def test_direct_energy_and_speed(self):
        part=self.parts[1];row=screen.assess(part,radius_m=.05,speed_m_s=10.)
        self.assertAlmostEqual(row['rotating_half_energy_J'],274.)
        self.assertAlmostEqual(row['rpm'],6000/math.pi)
        self.assertAlmostEqual(row['incremental_energy_vs_old_interface_J'],259.)
        self.assertAlmostEqual(row['minimum_extra_two_drive_mass_kg'],17.1)

    def test_tooth_speed_conflict(self):
        row=screen.assess(self.parts[2],radius_m=.075,speed_m_s=13.)
        self.assertTrue(row['checks']['torque']);self.assertFalse(row['checks']['speed'])
        self.assertFalse(row['drop_in_compatible'])

    def test_small_friction_torque_conflict(self):
        self.assertFalse(screen.assess(self.parts[0],radius_m=.075,speed_m_s=13.)['checks']['torque'])

    def test_quadratic_energy_radius_scaling(self):
        a=screen.assess(self.parts[1],radius_m=.04,speed_m_s=10.)
        b=screen.assess(self.parts[1],radius_m=.08,speed_m_s=10.)
        self.assertAlmostEqual(a['rotating_half_energy_J'],4*b['rotating_half_energy_J'])

    def test_no_false_proof_from_good_ratings(self):
        p=copy.deepcopy(self.parts[0]);p.update(torque_Nm=200.,mass_kg=.5,rotor_J_kg_m2=.0001)
        row=screen.assess(p,radius_m=.075,speed_m_s=1.)
        self.assertTrue(row['drop_in_compatible'])
        self.assertFalse(row['full_design_feasibility_established'])

    def test_invalid_inputs(self):
        for value in (0.,-1.,float('nan'),float('inf'),True):
            with self.subTest(value=value),self.assertRaises(ValueError):
                screen.assess(self.parts[0],radius_m=value,speed_m_s=13.)
        for key in ('mass_kg','rotor_J_kg_m2','maximum_rpm','release_s'):
            p=copy.deepcopy(self.parts[0]);p[key]=float('nan')
            with self.subTest(key=key),self.assertRaises(ValueError):
                screen.assess(p,radius_m=.075,speed_m_s=13.)

    def test_serialized_campaign(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'screen';report=screen.run(CONFIG,out)
            self.assertEqual(report['cases'],18);self.assertEqual(report['drop_in_candidates'],0)
            self.assertEqual(json.loads((out/'summary.json').read_bytes()),report)
            with self.assertRaises(ValueError):screen.run(CONFIG,out)

    def test_ogura_units_and_separate_allocation_limits(self):
        data=json.loads(Path('simulation/configs/n10-ogura-disconnect-comparator.json').read_bytes())
        p=data['candidates'][0];u=data['original_units'];c=data['conversion']
        self.assertAlmostEqual(p['torque_Nm'],u['static_torque_ft_lbf']*c['ft_lbf_to_Nm'])
        self.assertAlmostEqual(p['mass_kg'],u['weight_lb']*c['lb_to_kg'])
        self.assertAlmostEqual(p['armature_J_kg_m2'],u['armature_J_kg_cm2']*c['kg_cm2_to_kg_m2'])
        row=screen.assess(p,radius_m=.04,speed_m_s=13.)
        self.assertTrue(row['checks']['speed']);self.assertTrue(row['checks']['torque'])
        self.assertFalse(row['checks']['allocated_interface_mass'])
        self.assertFalse(row['checks']['allocated_output_inertia'])


if __name__=='__main__':unittest.main()
