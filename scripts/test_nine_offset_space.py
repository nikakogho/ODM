"""Cross-check storage per side using absolute lengths, box dimensions and mass."""
from itertools import product
import json
from math import pi, prod
from pathlib import Path
import unittest

from scripts import nine_offset_space as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


class OffsetSpace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.rows = cls.data['rows']
        cls.rates = [pi*5.5**2, 15000/45, 30000/115, 29000/76]  # mL per metre

    def test_archive_and_limits(self):
        self.assertEqual(self.data,read('nine-offset-space'))
        self.assertEqual(self.data['sources'],study.sources())
        for key in ('allTicksUpperMl','actualPacking','installedKg','physicalFit','completeProjectUsd'):
            self.assertIsNone(self.data[key])
        shapes = read('nine-lower-offset')
        guarded, = [r for r in shapes['rows'] if r['mask']=='guarded']
        for boxes,key in ((shapes['representative'],'representativeMl'),
                          (guarded['boxes'],'guardedMl')):
            self.assertEqual(len(boxes),2)
            for box in boxes:
                ml = prod(2*h for h in box['halfMm'])/1000
                self.assertAlmostEqual(self.data[key],ml)
        self.assertAlmostEqual(self.data['representativeMl'],950)
        self.assertAlmostEqual(self.data['guardedMl'],1059.650230337)

    def test_reject_asymmetry_and_pair_as_single(self):
        boxes = read('nine-lower-offset')['representative']
        boxes[1]['halfMm'].reverse()
        with self.assertRaises(ValueError):
            study.dimensions(boxes,1.9)
        with self.assertRaises(ValueError):
            study.dimensions([boxes[0],boxes[0]],.95)

    def test_covered_and_sampled(self):
        scope = read('nine-stock-scope')
        self.assertEqual([row['basis'] for row in self.rows],scope['basis'])
        ten, = [r for r in scope['rows'] if r['carriedM']==10]
        self.assertIsNone(ten['allTicksUpperL'])
        runs = read('nine-inventory-runs')['rows']
        self.assertEqual(sum(r['boundedThroughS']==24 for r in runs),8)
        shortest = min(r['minPaidM'] for r in runs)
        covered = min(min(r['tickLowerM'],r['reading22M']) for r in runs)
        # The scope report measures litres for the pair. The direct trace
        # calculation measures millilitres for one 5 m inventory.
        for row,rate,sample,bound in zip(self.rows,self.rates,ten['sampledL'],ten['boundedL'],strict=True):
            self.assertAlmostEqual(row['sampledMl'],(5-shortest)*rate)
            self.assertAlmostEqual(row['coveredMl'],(5-covered)*rate)
            self.assertAlmostEqual(2*row['sampledMl'],1000*sample)
            self.assertAlmostEqual(2*row['coveredMl'],1000*bound)
            self.assertAlmostEqual(row['roomMl']+row['coveredMl'],self.data['representativeMl'])
            self.assertAlmostEqual(row['roomPct'],100*(1-bound/1.9))
            self.assertAlmostEqual(row['guardedRoomMl']+row['coveredMl'],self.data['guardedMl'])
        self.assertAlmostEqual(min(row['roomMl'] for row in self.rows),1.75803936)

    def test_mass_and_paid_length_agree(self):
        shift = read('nine-offset-shift')
        self.assertIsNone(shift['enclosureMassKg'])
        self.assertCountEqual([(r['stepMs'],r['sample']) for r in shift['rows']],
                              product((.25,.5),('minimum','maximum','at22')))
        kg_per_m = read('nine-stock')['kgPerM']
        for r in shift['rows']:
            self.assertAlmostEqual(r['storedKg']+r['activeKg'],10*kg_per_m)
        stored = max(r['storedKg'] for r in shift['rows'])/(2*kg_per_m)
        runs = read('nine-stock-motion')['rows']
        self.assertCountEqual([r['dt'] for r in runs],[.00025,.0005])
        outside = max(r['availableEachM']-r['paidRangeM'][0] for r in runs)
        self.assertAlmostEqual(outside,stored)
        for row,rate in zip(self.rows,self.rates,strict=True):
            self.assertAlmostEqual(row['lighterMl'],outside*rate)
            self.assertAlmostEqual(row['offsetMl'],stored*rate)
            self.assertLess(row['lighterMl'],row['coveredMl'])


if __name__=='__main__':
    unittest.main()
