"""Independent contact-wrench controls and truthful failure classification."""
import json
import math
from pathlib import Path
from types import SimpleNamespace
import unittest

from scripts.contact_assisted_screen import empty_audit, observe, config_for, assess
from scripts.contact_pickup_statics import required_contact
from scripts.report_contact_first import classify


def contact(height, normal=200., brace=(0., 0., 0.)):
    # Direct Cartesian r x F, with a wall point 0.45 m in front.
    r = (0., height, .45)
    force = (0., 0., -normal)
    moment = (r[1]*force[2]-r[2]*force[1],
              r[2]*force[0]-r[0]*force[2],
              r[0]*force[1]-r[1]*force[0])
    return SimpleNamespace(wall=SimpleNamespace(normal_n=normal, moment_about_com_n_m=moment),
                           ground=SimpleNamespace(force_n=(0., 0., 0.)),
                           brace_force_n=brace, brace_torque_n_m=(0., 0., 0.))


class ContactScreenTests(unittest.TestCase):
    def test_independent_free_body_solution_scales_force_not_contact_height(self):
        # Eye 0.2 m wallward of COM. Anchor is 2 m higher and 0.8 m
        # further wallward: vertical/normal ratio 2.5, required dy=-0.5 m.
        eye = [(-.2, 1., .2), (.2, 1., .2)]
        anchors = [(-.2, 3., 1.), (.2, 3., 1.)]
        light = required_contact((0., 1., 0.), eye, anchors, 60., 10.)
        heavy = required_contact((0., 1., 0.), eye, anchors, 120., 10.)
        self.assertAlmostEqual(light['contact_height_relative_COM_m'], -.5)
        self.assertAlmostEqual(light['wall_normal_N'], 240.)
        self.assertAlmostEqual(heavy['wall_normal_N'], 480.)
        self.assertAlmostEqual(heavy['contact_height_relative_COM_m'], -.5)
        self.assertAlmostEqual(heavy['pitch_residual_Nm'], 0.)
        self.assertTrue(heavy['foot_region_necessary'])

    def test_foot_force_and_torso_force_are_not_interchangeable(self):
        foot, torso = empty_audit(), empty_audit()
        observe(foot, contact(-.5))
        observe(torso, contact(.15))
        self.assertAlmostEqual(foot['minimum_contact_height_m'], -.5)
        self.assertEqual(foot['foot_region_violation_count'], 0)
        self.assertEqual(torso['foot_region_violation_count'], 1)
        # The same normal force at these heights reverses the moment sign.
        self.assertLess(contact(-.5).wall.moment_about_com_n_m[0]*contact(.15).wall.moment_about_com_n_m[0], 0.)

    def test_missing_contact_cannot_pass_by_empty_extrema(self):
        a = empty_audit()
        observe(a, contact(-.5, 0.))
        self.assertIsNone(a['minimum_contact_height_m'])
        self.assertEqual(a['foot_region_violation_count'], 1)
        with self.assertRaises(ValueError):
            observe(a, contact(-.5, math.nan))

    def test_hidden_brace_is_reported(self):
        a = empty_audit()
        observe(a, contact(-.5, brace=(3., 4., 0.)))
        self.assertEqual(a['maximum_brace_force_N'], 5.)

    def test_sweep_keeps_person_and_equipment_separate_and_input_immutable(self):
        source = Path('simulation/scenarios/e02_supported_reference.json').read_text()
        c = json.loads(source)
        before = json.dumps(c, sort_keys=True)
        out = config_for(c, 'front', 60., 66.743)
        self.assertEqual(out['person']['mass_kg'], 60.)
        self.assertEqual(out['equipment']['mass_kg'], 66.743)
        self.assertEqual(json.dumps(c, sort_keys=True), before)
        for mass in (59., 121., math.nan):
            with self.assertRaises(ValueError):
                config_for(c, 'front', mass, 66.743)

    def test_numerical_failure_or_wrong_fault_cannot_be_success(self):
        a = empty_audit()
        observe(a, contact(-.5))
        row = dict(execution_completed=True, passed_numerical_gates=False,
                   fault_requested='remote_heartbeat_loss',
                   summary=dict(contact_audit=a, fault_code='DRIVE_POWER_LOSS',
                                final_com_speed_m_per_s=0., final_body_angular_speed_rad_per_s=0.,
                                wall_support_lost_during_ascent=False, fault_descent_m=0.))
        r = assess(row)
        self.assertFalse(r['reduced_pad_case_passed'])
        self.assertFalse(r['checks']['expected_outcome'])
        self.assertTrue(r['foot_region_necessary_screen'])
        self.assertFalse(r['physical_foot_contact_implemented'])

    def test_fault_hold_is_a_successful_stop_not_a_completed_ascent(self):
        a = empty_audit()
        observe(a, contact(.1))
        row = dict(execution_completed=True, passed_numerical_gates=True,
                   fault_requested='dual_drive_power_loss', summary=dict(
                       completed=False, terminal_state='I2_2C_FAULT_BRAKE_HELD',
                       fault_code='DRIVE_POWER_LOSS', holding_brakes_applied_at_terminal=True,
                       contact_audit=a, final_com_speed_m_per_s=0.,
                       final_body_angular_speed_rad_per_s=0.,
                       wall_support_lost_during_ascent=False, fault_descent_m=.003))
        self.assertTrue(classify(row)['reduced_pad_pass'])
        self.assertFalse(classify(row)['foot_region_necessary_pass'])
        row['summary']['terminal_state'] = 'TIMEOUT'
        self.assertFalse(classify(row)['reduced_pad_pass'])


if __name__ == '__main__':
    unittest.main()
