"""Rebuild the price ceilings before the service pair and combined package."""
from itertools import product
import json
from pathlib import Path
import unittest

from scripts import nine_retained as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def key(row):
    return row['stockM'],row['sizes'],row['storagePairUsd']


def cents(value):
    return round(100*value)


class RetainedCosts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.rows = cls.data['rows']
        cls.old = read('nine-package-room')['rows']

    def test_archive_and_inventory(self):
        self.assertEqual(self.data,read('nine-retained'))
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['paidUsd'],416.29)
        self.assertEqual(self.data['servicePairUsd'],872.77)
        self.assertEqual(self.data['servicePairUsd'],read('nine-cost-room')['brakePairUsd'])
        for field in ('completeProjectUsd','completeNewUsd','equivalentPairUsd','compatible'):
            self.assertIsNone(self.data[field])
        self.assertCountEqual(map(key,self.rows),product((45.72,60.96),(1,2,3),(129.90,169.90,248)))
        self.assertEqual(list(map(key,self.rows)),list(map(key,self.old)))

    def test_cents_from_retained_items(self):
        paid = sum(cents(v['paid']) for v in read('budget')['inventory'])
        self.assertEqual(paid,41629)
        for row in self.rows:
            length,sizes,storage = key(row)
            with self.subTest(case=key(row)):
                # Retain the limiter pair and the entire purchased line stock.
                line = 20995 if length==45.72 else 27495
                fixed = line+25800+sizes*17499+cents(storage)
                new = fixed+35834+30499
                self.assertEqual(row['otherNewUsd'],new/100)
                self.assertEqual(row['otherWithPaidUsd'],(new+paid)/100)
                for label,target in [('preferred',200000),('stretch',300000)]:
                    self.assertEqual(row[label+'ServiceRoomUsd'],(target-new-paid)/100)
                    self.assertEqual(row[label+'CombinedRoomUsd'],(target-fixed-paid)/100)

    def test_reverses_prior_price_removal(self):
        for row,old in zip(self.rows,self.old,strict=True):
            package, = [r for r in old['comparisons'] if r['key']=='RS04 with priced pack']
            self.assertEqual(package['priceUsd'],663.33)
            # Adding back service must reproduce the exact original subtotal
            # including the package, and its signed room at the stretch figure.
            self.assertEqual(cents(row['otherWithPaidUsd'])+87277,
                             cents(old['retainedWithPaidUsd'])+66333)
            self.assertEqual(cents(row['stretchServiceRoomUsd'])-87277,cents(package['leftUsd']))
            for k in ('preferred','stretch'):
                self.assertEqual(cents(row[k+'CombinedRoomUsd'])-87277,cents(old[k+'RoomUsd']))

    def test_decision_boundaries(self):
        for n,limits,positive,affordable in [(1,(-35.56,147.54),5,6),
                                            (2,(-210.55,-27.45),0,3),
                                            (3,(-385.54,-202.44),0,0)]:
            rows = [r for r in self.rows if r['sizes']==n]
            values = [r['preferredServiceRoomUsd'] for r in rows]
            self.assertEqual((min(values),max(values)),limits)
            self.assertEqual(sum(v>0 for v in values),positive)
            self.assertEqual(sum(r['stretchServiceRoomUsd']>=872.77 for r in rows),affordable)
        combined = [r['preferredCombinedRoomUsd'] for r in self.rows]
        self.assertEqual((min(combined),max(combined)),(277.79,810.87))
        self.assertLess(max(combined),self.data['servicePairUsd'])

    def test_alternative_subtotals_and_optimistic_ceiling(self):
        prices = {'BFK458-12N':87277,'BFK457-12 Basic':52806,'BFK457-12 Compact':59807,
                  'Separate price comparison 1':86204,'Separate price comparison 2':87279}
        for row,old in zip(self.rows,self.old,strict=True):
            self.assertCountEqual([r['name'] for r in row['comparisons']],prices.keys())
            for case in row['comparisons']:
                price = prices[case['name']]
                total = cents(row['otherWithPaidUsd'])+price
                self.assertEqual(case['pairUsd'],price/100)
                self.assertEqual(case['listedNewUsd'],(total-41629)/100)
                self.assertEqual(case['listedWithPaidUsd'],total/100)
                self.assertEqual(case['preferredRoomUsd'],(200000-total)/100)
                self.assertEqual(case['stretchRoomUsd'],(300000-total)/100)
            self.assertEqual(min(cents(c['priceUsd']) for c in old['comparisons']),13449)
            optimistic = cents(row['preferredServiceRoomUsd'])+35834+30499-52806-13449
            self.assertEqual(row['optimisticBeforeSupplyRoomUsd'],optimistic/100)
        room = [r['optimisticBeforeSupplyRoomUsd'] for r in self.rows]
        self.assertEqual((min(room),max(room)),(-384.76,148.32))
        self.assertEqual(max(r['optimisticBeforeSupplyRoomUsd'] for r in self.rows
                             if r['sizes']>=2),-26.67)


if __name__=='__main__':
    unittest.main()
