import json
import unittest

from scripts.contact_centre import PLAN, optimum, report


class CentreTests(unittest.TestCase):
    def test_balanced_and_inconsistent_synthetic_shares(self):
        self.assertEqual(optimum([.25, .75]), (0., .25))
        self.assertEqual(optimum([-.25, 1.25]), (0., -.25))
        self.assertEqual(optimum([0., .5]), (.25, .25))

    def test_fixed_optimum_against_perturbations(self):
        values = [-.4, .13, .22]
        offset, worst = optimum(values)
        for d in (-.1, -.001, .001, .1):
            self.assertLess(min(min(x+offset+d, 1-x-offset-d) for x in values), worst)

    def test_replay_matches_frozen_results(self):
        saved = json.loads((PLAN.parent / 'summary.json').read_bytes())
        actual = report()
        self.assertEqual(len(actual['by_mass']), 8)
        for key in ('common', 'from_twenty', 'by_mass'):
            runs = actual[key] if key=='by_mass' else [actual[key]]
            prior = saved[key] if key=='by_mass' else [saved[key]]
            for a, b in zip(runs, prior, strict=True):
                self.assertEqual(a['failures'], b['failures'])
                self.assertAlmostEqual(a['minimum_share'], b['minimum_share'], places=9)
                self.assertLess(a['max_abs_share_error'], 1e-9)
                if key == 'by_mass':
                    self.assertEqual(a['passed'], 54)
                    self.assertGreater(a['minimum_share'], .1)
                else:
                    self.assertLess(a['minimum_share'], 0.)
        self.assertEqual(actual['common']['cases'], 432)
        self.assertEqual(actual['from_twenty']['cases'], 324)
