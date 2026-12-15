"""Reconcile single and paired storage prices, carried mass and shared volume."""
from itertools import product
import json
from pathlib import Path
import unittest

from scripts import nine_split_budget as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


class SplitBudget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.rows = cls.data['rows']
        cls.examples = {r['name']:r for r in read('nine-packspace-inputs')['examples']}

    def test_archive_and_scope(self):
        self.assertEqual(self.data,read('nine-split-budget'))
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['paidUsd'],416.29)
        for field in ('installedKg','completeProjectUsd','completeNewUsd','physicalFit','motionVerified'):
            self.assertIsNone(self.data[field])
        self.assertEqual(len(self.rows),12)
        self.assertEqual([(r['carriedM'],r['name']) for r in self.rows],
                         list(product((10,20,32,50),self.examples)))

    def test_net_mass_across_inventories(self):
        motion = read('nine-range-motion')
        original, = {r['gearKg'] for r in motion['control']}
        saved = motion['savedKg']
        self.assertAlmostEqual(saved,18*.082)
        kg32, = {r['gearKg'] for r in motion['rows']}
        kg10, = {r['gearKg'] for r in read('nine-stock-motion')['rows']}
        for row in self.rows:
            m = row['carriedM']
            empty = self.examples[row['name']]['emptyKg']
            gear = original-(50-m)*.082
            self.assertAlmostEqual(row['gearKg'],gear)
            if m in (10,32,50):
                self.assertAlmostEqual(row['gearKg'],{10:kg10,32:kg32,50:original}[m])
            if empty is None:
                self.assertIsNone(row['pairKg'])
                self.assertIsNone(row['additiveKg'])
            else:
                self.assertAlmostEqual(row['pairKg'],2*empty)
                self.assertAlmostEqual(row['additiveKg'],gear+2*empty)
        thirty, = [r for r in self.rows if r['carriedM']==32 and r['withinPairUpper']]
        self.assertEqual(thirty['name'],'Petzl BUCKET 30')
        self.assertAlmostEqual(original-thirty['additiveKg'],.006)

    def test_two_prices_one_combined_volume(self):
        split = read('nine-map-split')
        cap, = {r['maxLitres'] for r in split['rows'] if r['shape']=='common'}
        self.assertEqual(self.data['pairUpperL'],cap)
        scope = read('nine-stock-scope')
        by_length = {r['carriedM']:r for r in scope['rows']}
        active = 2*min(r['minPaidM'] for r in read('nine-inventory-runs')['rows'])
        for row in self.rows:
            m,name = row['carriedM'],row['name']
            example = self.examples[name]
            amount = (m-active)*example['litres']/example['metres']
            self.assertAlmostEqual(row['labelL'],amount)
            self.assertAlmostEqual(row['labelL'],by_length[m]['sampledL'][scope['basis'].index(name)])
            self.assertIs(row['withinPairUpper'],amount<=cap)
        self.assertEqual([sum(r['withinPairUpper'] for r in self.rows if r['carriedM']==m)
                          for m in (10,20,32,50)],[3,3,1,0])

    def test_costs_against_one_bag_ledger(self):
        ledger = read('nine-stock-budget')
        one = {(r['stockM'],r['driveUsd'],r['sizes'],r['storageUsd']): r
               for r in ledger['rows'] if r['measurementUsd']==0}
        for row in self.rows:
            unit = self.examples[row['name']]['usd']
            stock = 60.96 if row['carriedM']==50 else 45.72
            self.assertEqual(row['stockM'],stock)
            self.assertEqual(row['pairUsd'],2*unit)
            for case,drive,sizes in ((row,358.34,0),(row['twoSizes'],358.34,2),
                                     (row['productPageDrive'],510,0),(row['twoSizesProductPageDrive'],510,2)):
                base = one[stock,drive,sizes,unit]
                new = round(100*base['listedNewUsd'])+round(100*unit)
                self.assertEqual(case['listedNewUsd'],new/100)
                self.assertEqual(case['listedWithPaidUsd'],(new+41629)/100)
                self.assertEqual(case['stretchRoomUsd'],(300000-new-41629)/100)


if __name__=='__main__':
    unittest.main()
