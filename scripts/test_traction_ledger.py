"""Accounting checks on the two virtual traction comparisons."""
from collections import Counter
from copy import deepcopy
from math import fsum
import unittest
from scripts import traction_ledger as t


class TractionLedger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = t.read(t.OUTPUT)
        cls.spec = t.read(t.INPUT)
        cls.scope = t.read('project/climb-scope.json')
        cls.archived = t.read(cls.scope['source'])['components']

    def test_replay_and_scope(self):
        self.assertEqual(t.report(),self.data)
        groups = self.data['archived']
        self.assertEqual(sum(g['rows'] for g in groups.values()),103)
        self.assertAlmostEqual(fsum(g['kg'] for g in groups.values()),62.14300191)
        seen = Counter()
        for label,g in groups.items():
            subset = [r for r in self.archived if r['group'] in g['groups']]
            seen.update(r['name'] for r in subset)
            self.assertAlmostEqual(fsum(r['mass_kg'] for r in subset),g['kg'])
            self.assertEqual(len(subset),g['rows'])
        self.assertEqual(set(seen.values()),{1})
        self.assertEqual(len(seen),103)
        self.assertEqual(groups['holding']['rows'],15)
        self.assertEqual(groups['winding']['rows'],16)
        self.assertAlmostEqual(groups['holding']['kg'],9.96+2.017415048+4.545300373)
        self.assertEqual(self.data['archivedCalipersUsd'],2709.12)
        self.assertEqual(self.data['historicalGapUsd'],1583.71)

    def test_independent_subtotals(self):
        light,heavy = self.data['cases']
        self.assertEqual((light['name'],heavy['name']),('PLE080','PLF80/90'))
        self.assertEqual([len(c['endpoints']) for c in (light,heavy)],[2,1])
        common = 2*1.4+2.5+.8+1.2+2+.6
        stress = 2*2.48+9.483225712+2.65934
        self.assertAlmostEqual(common,self.data['commonKg'])
        self.assertAlmostEqual(stress,self.data['stressKg'])
        for unit,case in zip((2.6,2.7,4.5),light['endpoints']+heavy['endpoints'],strict=True):
            subtotal = common+2*(2.9+unit)
            self.assertAlmostEqual(case['subtotalKg'],subtotal)
            self.assertAlmostEqual(case['residualKg'],40-subtotal)
            self.assertAlmostEqual(case['stressSubtotalKg'],subtotal+stress)
            self.assertAlmostEqual(case['stressResidualKg'],40-subtotal-stress)
            for f,s in zip((.4,.45,.5),case['split'],strict=True):
                self.assertEqual(f,s['lowerFraction'])
                self.assertAlmostEqual(s['upperResidualKg'],40*(1-f)-subtotal+2.6)
                self.assertAlmostEqual(s['withPriorLimitersKg'],s['upperResidualKg']-4.96)
        self.assertTrue(all(0 < v['stressResidualKg'] < 2 for v in light['endpoints']))
        self.assertLess(heavy['endpoints'][0]['stressResidualKg'],0)
        for c in (light,heavy):
            for key in ('installedKg','additionalUsd','totalUsd'):
                self.assertIsNone(c[key])
            for v in c['endpoints']:
                self.assertTrue(all(r['withPriorLimitersKg']<0 for r in v['split'][1:]))

    def test_scope_drift(self):
        changed = deepcopy(self.archived)
        changed[0]['mass_kg'] += .1
        with self.assertRaises(ValueError):
            t.groups(changed,self.scope)
        for key,value in [('priceUsd',0),('unitKg',[3,2])]:
            spec = deepcopy(self.spec)
            spec['gears'][0][key] = value
            with self.assertRaises(ValueError):
                t.compare(spec,self.data['archived'],t.read('project/carried-mass.json'),[.45])
