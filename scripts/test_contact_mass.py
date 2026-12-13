"""Offline regression and limiting-case checks for the virtual fixture."""
import json
import unittest
from copy import deepcopy

from scripts import contact_mass as mass


class MassTransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads(mass.PROTOCOL.read_bytes())
        cls.config = json.loads((mass.ROOT / cls.plan['config']).read_bytes())
        cls.cases = list(mass.poses(cls.config, cls.plan))
        cls.result = mass.report()

    def test_full_cross_and_replay(self):
        saved = json.loads((mass.HERE / 'summary.json').read_bytes())
        self.assertEqual(len(self.cases), 54)
        self.assertEqual(len(self.result['trials']), 8)
        self.assertEqual(self.result['poses'], saved['poses'])
        for computed, archive in zip(self.result['trials'], saved['trials'], strict=True):
            for k in ('equipment_kg', 'all_pass', 'nominal_passed', 'passed',
                      'negative_reaction', 'failed_checks'):
                self.assertEqual(computed[k], archive[k])
            for a, b in zip(computed['shares'], archive['shares'], strict=True):
                self.assertAlmostEqual(a, b, places=9)
            self.assertLess(computed['max_external_error_N'], 1e-7)
        self.assertTrue(self.result['trials'][-1]['all_pass'])

    def test_independent_balance_in_symmetric_case(self):
        c = deepcopy(self.config)
        c['eye_z_m'] = (c['person_com_m'][2] + c['equipment_com_m'][2]) / 2
        c['roller_rows_y_m'] = [-.3, .3]
        a, b = mass.external(c, 60, 60, 0)
        self.assertAlmostEqual(a, b)
        self.assertGreater(a, 0.)

    def test_both_sides_of_each_boundary(self):
        def feasible(e):
            return all(mass.checked(c, p, e, h)['admitted'] for _, p, h, c in self.cases)
        limits = self.result['interval']
        lo, hi = limits['min_kg'], limits['max_kg']
        self.assertFalse(feasible(lo - .001))
        self.assertTrue(feasible(lo + .001))
        self.assertTrue(feasible(hi - .001))
        self.assertFalse(feasible(hi + .001))

    def test_nominal_agreement_can_mask_lost_contact(self):
        trial = next(t for t in self.result['trials'] if t['equipment_kg'] == 40)
        self.assertEqual(trial['nominal_passed'], 6)
        self.assertEqual(trial['negative_reaction'], 3)
        self.assertLess(min(trial['shares']), 0.)
        self.assertEqual(trial['passed'], 48)
        self.assertEqual({k for failed in trial['failed_checks'] for k in failed}, {'roller_low_N'})
