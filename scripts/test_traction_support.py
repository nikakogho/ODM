"""Reconcile the two versions of each archived interface entry."""
from copy import deepcopy
import unittest

from scripts import traction_support as study


class Support(unittest.TestCase):
    def test_reconciliation(self):
        result = study.read(study.OUTPUT)
        self.assertEqual(study.report(),result)
        self.assertAlmostEqual(result['bareKg'],2*8.8*.45359237)
        self.assertEqual(result['allowanceKg'],1.5)
        self.assertEqual(result['rollersKg'],.8)
        self.assertEqual([row['side'] for row in result['entries']],['left','right'])
        for key in ('installedInterfaceKg','confirmedOverlapKg','totalKg','totalUsd'):
            self.assertIsNone(result[key])
        for row,gear in zip(result['cases'],(5.2,5.4,9),strict=True):
            partial = 2.8+4.5+2+.6+5.8+gear+4.96+2.65934+.8
            self.assertAlmostEqual(row['remainingBeforeInterfaceKg'],40-partial)
            self.assertAlmostEqual(row['remainingWithBareKg'],40-partial-7.983225712)
            self.assertAlmostEqual(row['remainingWithBothKg'],40-partial-9.483225712)
            self.assertEqual(row['remainingWithBareKg']>0,gear<9)
            for f,trial in zip((.4,.45,.5),row['split'],strict=True):
                upper = 2.8+4.5+5.8+gear+4.96
                self.assertEqual(f,trial['lower'])
                self.assertAlmostEqual(trial['upperSpaceKg'],40*(1-f)-upper)
                self.assertAlmostEqual(trial['upperSpaceWithBareKg'],40*(1-f)-upper-7.983225712)
                self.assertLess(trial['upperSpaceWithBareKg'],0)
                self.assertEqual(trial['upperSpaceKg']>=0,f==.4 and gear<9)

    def test_reject_missing_support_and_unrelated_change(self):
        old = study.read(study.OLD)['components']
        current = study.read(study.read('project/climb-scope.json')['source'])['components']
        part = study.read(study.PART)
        for group in ('interface_support','interfaces','motor'):
            altered = deepcopy(current)
            next(v for v in altered if v['group']==group)['mass_kg'] += .001
            with self.assertRaises(ValueError):
                study.trace(old,altered,part)
        with self.assertRaises(ValueError):
            study.trace(old,current+[current[0]],part)
