import copy
import json
import unittest
from work import n10_whole_package_decision as d


class DecisionTests(unittest.TestCase):
    def test_load_scaling_and_loss_of_sharing(self):
        one=d.loads(66.743,120.,30.,1,.5);two=d.loads(66.743,120.,30.,2,.5)
        self.assertAlmostEqual(one['drum_torque_Nm'],2*two['drum_torque_Nm'])
        self.assertGreater(d.loads(66.743,120.,60.,1)['drum_torque_Nm'],142.)
        self.assertTrue(d.loads(66.743,120.,60.,2)['within_gear_142Nm'])

    def test_acceleration_is_not_omitted(self):
        self.assertTrue(d.loads(66.743,120.,45.,1)['within_ideal_command_120Nm'])
        self.assertFalse(d.loads(66.743,120.,45.,1,.5)['within_ideal_command_120Nm'])

    def test_actual_inventory_and_claim_boundaries(self):
        doc=json.loads(d.PACKAGE.read_bytes());geometry=json.loads(d.GEOMETRY.read_bytes())
        out=d.assess(doc,geometry)
        self.assertAlmostEqual(out['equipment_kg'],sum(r['mass_kg'] for r in doc['components']))
        self.assertAlmostEqual(out['combined_mass_kg']-out['equipment_kg'],120.)
        self.assertFalse(out['provisional_40kg_target_met'])
        self.assertTrue(out['reference_retained_for_reduced_simulation'])
        self.assertFalse(out['free_upright_equilibrium_established'])
        self.assertFalse(out['cheapness_established'])
        self.assertTrue(out['unpriced_components'])
        self.assertGreater(out['upright_support_coordinates'][1]['required_external_moment_norm_Nm'],100.)

    def test_moving_harness_not_used_to_hide_moment(self):
        doc=json.loads(d.PACKAGE.read_bytes());geometry=json.loads(d.GEOMETRY.read_bytes());before=copy.deepcopy(geometry)
        d.assess(doc,geometry)
        self.assertEqual(geometry,before)

    def test_bad_coordinates(self):
        for angle in (90.,-1.,float('nan')):
            with self.assertRaises(ValueError):d.loads(60.,120.,angle,1)
        for lines in (0,3,True,1.0):
            with self.assertRaises(ValueError):d.loads(60.,120.,0.,lines)
