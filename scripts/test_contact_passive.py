"""Controls and frozen receipts for the E04 wall height ablation."""
from copy import deepcopy
from dataclasses import replace
import json
import math
from types import SimpleNamespace
import unittest

from scripts.contact_passive import (PLAN, PROTOCOL, archive, compact, fixed_wrench,
                                     pair, sources, transition)


class WrenchControls(unittest.TestCase):
    def setUp(self):
        self.c = SimpleNamespace(wall_capacity_n=500., wall_half_height_m=.6,
                                 wall_half_width_m=.2)
        self.com, self.lower = (1., 4., 7.), (.8, 3.75, 7.1)
        self.wall = transition.ContactWrench(
            force_n=(0., 0., -150.), normal_n=150., penetration_m=.01,
            cop_world_m=(1., 4.6, 8.), moment_about_com_n_m=(-90., 0., 0.),
            torque_about_lower_n_m=(-127.5, 30., 0.), utilization=1., saturated=True)

    def test_constant_arm_changes_torque_and_work_only(self):
        w = fixed_wrench(self.wall, self.com, self.lower, .3, self.c)
        self.assertEqual(w.normal_n, self.wall.normal_n)
        self.assertEqual(w.force_n, self.wall.force_n)
        self.assertEqual(w.penetration_m, self.wall.penetration_m)
        self.assertEqual(w.cop_world_m, (1., 4.3, 8.))
        self.assertAlmostEqual(w.moment_about_com_n_m[0], -45.)
        self.assertAlmostEqual(w.torque_about_lower_n_m[0], -82.5)
        self.assertAlmostEqual(w.torque_about_lower_n_m[1], 30.)
        self.assertAlmostEqual(w.utilization, .5)
        self.assertFalse(w.saturated)
        # Work rate difference for angular velocity +2 rad/s along X.
        old = self.wall.torque_about_lower_n_m[0]
        self.assertAlmostEqual(2*(w.torque_about_lower_n_m[0]-old), 90.)
        self.assertEqual(self.wall.cop_world_m[1], 4.6)

    def test_vertical_translation_follows_com(self):
        w = fixed_wrench(self.wall, (1., 5., 7.), (.8, 4.75, 7.1), .3, self.c)
        self.assertAlmostEqual(w.cop_world_m[1], 5.3)
        self.assertAlmostEqual(w.torque_about_lower_n_m[0], -82.5)

    def test_unloaded_pad_and_invalid_offset(self):
        free = replace(self.wall, normal_n=0., force_n=(0., 0., 0.),
                       moment_about_com_n_m=(0., 0., 0.), torque_about_lower_n_m=(0., 0., 0.))
        self.assertIs(free, fixed_wrench(free, self.com, self.lower, .3, self.c))
        for offset in (math.nan, .61, -.61):
            with self.assertRaises(ValueError):
                fixed_wrench(self.wall, self.com, self.lower, offset, self.c)

    def test_matching_mission_failures_are_not_success(self):
        rows = [compact(json.loads(archive(60, dt).read_bytes())) for dt in (.0005, .00025)]
        for r in rows:
            r['decision']['reduced_pad_case_passed'] = False
            r['summary']['terminal_state'] = 'I2_2C_INCOMPLETE'
        result = pair(*rows)
        self.assertTrue(result['agreement'])
        self.assertFalse(result['both_missions_passed'])
        for key, delta in [('achieved_rise_m', .003), ('maximum_tension_n', 2.1)]:
            changed = deepcopy(rows)
            changed[1]['summary'][key] += delta
            self.assertFalse(pair(*changed)['agreement'])
        rows[0]['passed_numerical_gates'] = False
        self.assertFalse(pair(*rows)['agreement'])
        rows[0]['execution_completed'] = False
        self.assertFalse(pair(*rows)['agreement'])


class SavedStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads(PROTOCOL.with_name('summary.json').read_bytes())

    def test_archives_and_replay(self):
        self.assertTrue(self.saved['sources_unchanged'])
        self.assertEqual(self.saved['source_manifest'], sources())
        archived = [compact(json.loads(archive(*case).read_bytes()))
                    for case in PLAN['fixed_cases_kg_dt_s']]
        self.assertEqual(self.saved['active'], archived)
        self.assertTrue(self.saved['active_reproduced'])
        self.assertEqual(archived[1], self.saved['fresh_control'])
        for old in archived:
            self.assertTrue(old['decision']['reduced_pad_case_passed'])
            a = old['summary']['contact_audit']
            self.assertGreater(a['maximum_contact_height_m'], a['minimum_contact_height_m'])

    def test_matching_starts_and_applied_wrenches(self):
        for active, fixed in zip(self.saved['active'], self.saved['fixed'], strict=True):
            self.assertTrue(fixed['matched_start'])
            self.assertTrue(fixed['held_offset'])
            for key in ('input_hash', 'initial_frame_hash', 'initialization_hash', 'dt_s'):
                self.assertEqual(active[key], fixed[key])
            sample = json.loads(archive(int(active['kg']), active['dt_s']).read_bytes())['samples'][0]
            expected = sample['wall_cop_m'][1] - sample['com_m'][1]
            s = fixed['summary']
            self.assertAlmostEqual(s['height_check']['offset_m'], expected, places=12)
            audit = s['contact_audit']
            for key in ('minimum_contact_height_m', 'maximum_contact_height_m'):
                self.assertLessEqual(abs(audit[key]-expected), PLAN['limits']['fixed_height_error_m'])
            ticks = round(s['elapsed_time_s']/fixed['dt_s'])
            self.assertEqual(audit['evaluations'], 4*ticks+1)
            self.assertEqual(s['height_check']['evaluations'], 5*ticks+1)

    def test_independent_energy_and_pair_checks(self):
        for mode in ('active', 'fixed'):
            for row in self.saved[mode]:
                gates = {key: 0 <= row['energy'][key] <= PLAN['limits'][key] for key in (
                    'maximum_body_residual_j', 'maximum_rotor_residual_j',
                    'maximum_interface_mismatch_j')}
                self.assertEqual(row['numerical_gates'], gates)
                self.assertEqual(row['passed_numerical_gates'], all(gates.values()))
            for comparison in self.saved['comparisons'][mode]:
                a, b = [r for r in self.saved[mode] if r['kg'] == comparison['kg']]
                self.assertEqual([a['dt_s'], b['dt_s']], [.0005, .00025])
                self.assertEqual(pair(a, b), comparison)
                self.assertEqual(comparison['checks']['rise'], comparison['rise_difference_m'] <= .002)
                self.assertEqual(comparison['checks']['peak'], comparison['peak_difference_n'] <= 2.)

    def test_tilt_fault_is_preserved_even_if_brakes_apply(self):
        for r in self.saved['fixed']:
            self.assertTrue(r['execution_completed'])
            self.assertFalse(r['decision']['reduced_pad_case_passed'])
            self.assertEqual(r['summary']['fault_code'], 'BODY_TILT_LIMIT')
            self.assertFalse(r['decision']['checks']['final_angular_speed'])
            self.assertEqual(r['transitions'][-1]['state'], ['FAULT_STOP', 'BODY_TILT_LIMIT'])
            self.assertLess(r['transitions'][-1]['rise_m'], .5)
            self.assertFalse(r['decision']['foot_region_necessary_screen'])
            self.assertEqual(r['passed_numerical_gates'], (r['kg'], r['dt_s']) != (120, .0005))
        self.assertEqual([r['agreement'] for r in self.saved['comparisons']['fixed']], [True, False])


if __name__ == '__main__':
    unittest.main()
