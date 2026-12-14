"""Offline inventory and boundary checks, with no model integrations."""
from copy import deepcopy
import unittest

from scripts import carried_mass as mass


class CarriedMass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = mass.climb_scope.read('project/carried-mass.json')

    def test_reproduce_and_no_site_credit(self):
        d = self.data
        self.assertEqual(mass.report(),d)
        self.assertEqual(d['retainedKg'],62.14300191)
        self.assertEqual(d['gapAboveComparisonKg'],22.14300191)
        self.assertEqual(d['differenceAfterHarnessAndLineKg'],2.063215661)
        self.assertAlmostEqual(d['otherCarrierKg']-d['differenceAfterHarnessAndLineKg'],
                               d['gapAboveComparisonKg'])
        self.assertIsNone(d['wearableKg'])
        self.assertIsNone(d['siteKg'])

    def test_historical_quantities(self):
        d = self.data
        lines = d['driveAndPowerEntries']
        self.assertEqual([r['qty'] for r in lines],[2,2,2,2,2,4,1,1,1])
        self.assertEqual([r['unitKg'] for r in lines[-4:]],[2.49,2.5,.8,1.2])
        self.assertEqual(d['owned']['motorReferenceAlreadyIncludedKg'],2.8)
        self.assertEqual(d['owned']['measuredUnits'],0)
        self.assertAlmostEqual(sum(l['unitKg']*l['qty'] for l in lines),d['driveAndPowerKg'],places=8)
        self.assertAlmostEqual(d['driveAndPowerKg']+d['otherRetainedKg'],d['retainedKg'])
        self.assertAlmostEqual(d['otherCarrierKg']+d['harnessAllowanceKg']+d['lineAllowanceKg'],
                               d['otherRetainedKg'])

    def test_person_separate(self):
        scenarios = self.data['scenarios']
        for key, mass_kg in [('historicalTrial',40),('retained',62.14300191),
                             ('historicalSimulation',66.74300191),('actual',None)]:
            cases = scenarios[key]
            self.assertEqual([c['personKg'] for c in cases],[60,90,120])
            for c in cases:
                self.assertEqual(c['equipmentKg'],mass_kg)
                if mass_kg is None:
                    self.assertIsNone(c['combinedKg'])
                else:
                    self.assertAlmostEqual(c['combinedKg']-c['personKg'],mass_kg)

    def test_new_evidence_requires_review(self):
        owned = mass.climb_scope.read(mass.FILES['owned'])
        order = mass.climb_scope.read(owned['inventorySource'])['inventory']
        pair = self.data['driveAndPowerEntries'][0]
        invalid = deepcopy(order)
        invalid[0]['qty'] += 1
        with self.assertRaises(ValueError):
            mass.owned_check(owned,invalid,pair)
        owned['items'][0]['measuredUnitKg'] = 1.4
        with self.assertRaises(ValueError):
            mass.owned_check(owned,order,pair)


if __name__=='__main__':
    unittest.main()
