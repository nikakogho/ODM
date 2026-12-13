"""Acceptance controls for a single additional fixed-height trajectory."""
from copy import deepcopy
import json
import unittest

from scripts.contact_refine import BASELINE, PLAN, PROTOCOL, compare, hashes, saved


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.ref = saved()
        # A synthetic identical-output comparison for isolated negative controls.
        self.other = deepcopy(self.ref)
        self.other['dt_s'] = PLAN['new_dt_s']

    def test_same_fault_is_not_mission_success(self):
        result = compare(self.ref, self.other)
        self.assertTrue(result['agreement'])
        self.assertFalse(result['both_missions_passed'])
        self.other['summary']['fault_code'] = 'NONE'
        self.assertFalse(compare(self.ref, self.other)['agreement'])

    def test_changed_reference_or_offset_cannot_pass(self):
        for key in ('input_hash', 'initialization_hash', 'initial_frame_hash'):
            self.assertFalse(compare(self.ref, {**self.other, key: 'different'})['agreement'])
        self.assertFalse(compare(self.ref, self.ref)['agreement'])
        for key in ('offset_m', 'maximum_error_m', 'evaluations'):
            modified = deepcopy(self.other)
            modified['summary']['height_check'][key] += 1
            self.assertFalse(compare(self.ref, modified)['agreement'])

    def test_numerical_limits_and_execution(self):
        for key, delta in [('maximum_tension_n', 2.001), ('achieved_rise_m', .00201)]:
            modified = deepcopy(self.other)
            modified['summary'][key] += delta
            self.assertFalse(compare(self.ref, modified)['agreement'])
        for key in ('execution_completed', 'passed_numerical_gates'):
            self.assertFalse(compare(self.ref, {**self.other, key: False})['agreement'])

    def test_original_failure_preserved(self):
        original = json.loads(BASELINE.read_bytes())
        pair, = [r for r in original['comparisons']['fixed'] if r['kg'] == 120]
        self.assertFalse(pair['agreement'])
        self.assertFalse(pair['checks']['numerical'])
        self.assertFalse(pair['both_missions_passed'])


class ReceiptTests(unittest.TestCase):
    def test_saved_comparison(self):
        result = json.loads(PROTOCOL.with_name('summary.json').read_bytes())
        self.assertEqual(result['hashes'], hashes())
        self.assertTrue(result['sources_unchanged'])
        a, b = result['reference'], result['refined']
        self.assertEqual(a, saved())
        self.assertEqual(result['comparison'], compare(a, b))
        self.assertEqual([a['dt_s'], b['dt_s']], [.00025, .000125])
        for r in (a, b):
            self.assertTrue(r['execution_completed'])
            s = r['summary']
            self.assertEqual(s['fault_code'], 'BODY_TILT_LIMIT')
            self.assertEqual(r['transitions'][-1]['sampled_s'], 3.58)
            self.assertEqual(s['contact_audit']['minimum_wall_normal_N'], 0.)
            self.assertFalse(r['decision']['reduced_pad_case_passed'])
            n = round(s['elapsed_time_s']/r['dt_s'])
            self.assertEqual(s['height_check']['evaluations'], 5*n+1)
            self.assertEqual(s['contact_audit']['evaluations'], 4*n+1)
            for key in ('minimum_contact_height_m', 'maximum_contact_height_m'):
                self.assertAlmostEqual(s['contact_audit'][key], a['summary']['height_check']['offset_m'],
                                       delta=1e-10)
            gates = {k: 0 <= r['energy'][k] <= maximum for k, maximum in [
                ('maximum_body_residual_j', .001), ('maximum_rotor_residual_j', 1e-8),
                ('maximum_interface_mismatch_j', .02)]}
            self.assertEqual(r['numerical_gates'], gates)
            self.assertEqual(r['passed_numerical_gates'], all(gates.values()))
        x, y = a['summary'], b['summary']
        self.assertEqual(result['comparison']['checks']['peak'],
                         abs(x['maximum_tension_n']-y['maximum_tension_n']) <= 2.)
        self.assertEqual(result['comparison']['checks']['rise'],
                         abs(x['achieved_rise_m']-y['achieved_rise_m']) <= .002)
        self.assertEqual(result['numerical_agreement'], all(result['comparison']['checks'].values()))
        self.assertTrue(result['numerical_agreement'])


if __name__ == '__main__':
    unittest.main()
