"""Check the paired price screen against both retained items and earlier subtotals."""
from itertools import product
import json
from pathlib import Path
import unittest

from scripts import nine_scope_cost as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def cents(usd):
    return round(100*usd)


def key(row):
    return row['stockM'],row['sizes'],row['storagePairUsd']


class ScopeCost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.rows = cls.data['rows']
        cls.previous = read('nine-package-room')['rows']

    def test_archive_and_cases(self):
        self.assertEqual(self.data,read('nine-scope-cost'))
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['paidUsd'],416.29)
        self.assertEqual(self.data['verifiedCreditUsd'],0)
        for field in ('completeProjectUsd','compatible'):
            self.assertIsNone(self.data[field])
        self.assertEqual(list(map(key,self.rows)),list(map(key,self.previous)))
        self.assertCountEqual(map(key,self.rows),product((45.72,60.96),(1,2,3),(129.90,169.90,248)))

    def test_retained_items_once(self):
        paid = sum(cents(x['paid']) for x in read('budget')['inventory'])
        self.assertEqual(paid,41629)
        for row,old in zip(self.rows,self.previous,strict=True):
            stock,count,pair = key(row)
            with self.subTest(case=key(row)):
                line = 20995 if stock==45.72 else 27495
                new = line + 17499*count + cents(pair)
                total = new + paid
                self.assertEqual(row['retainedNewUsd'],new/100)
                self.assertEqual(row['retainedWithPaidUsd'],total/100)
                self.assertEqual(row['preferredRoomUsd'],(200000-total)/100)
                self.assertEqual(row['stretchRoomUsd'],(300000-total)/100)
                mobility = 200000-total-25800-15039
                self.assertEqual(row['mobilityBeforeSupplyUsd'],(mobility-87277)/100)
                self.assertEqual(row['mobilityIfServiceIncludedUsd'],mobility/100)
                # #622 already removed both drives and the supply.
                for field in ('retainedNewUsd','retainedWithPaidUsd'):
                    self.assertEqual(cents(old[field])-cents(row[field]),87277+25800)

    def test_pair_prices_and_exclusions(self):
        unbranded = read('price-inputs')['integrated']
        compact = read('system-inputs')['compact']
        prices = {'Unbranded':2*cents(unbranded['unitUsd']),
                  'Unbranded coupon':2*cents(unbranded['discountedUsd']),
                  'ACE-51':2*cents(compact['bareUsd'])}
        prices.update({r['name']:2*cents(r['listingUsd']) for r in read('drive-inputs')['commercial']})
        self.assertEqual(len(prices),5)
        self.assertEqual(min(prices.values()),208810)
        for row,old in zip(self.rows,self.previous,strict=True):
            controls = {r['key']:r for r in old['comparisons']}
            self.assertCountEqual([r['key'] for r in row['comparisons']],prices.keys())
            for item in row['comparisons']:
                name = item['key']
                price = prices[name]
                left = 300000-cents(row['retainedWithPaidUsd'])-price
                self.assertEqual(item['priceUsd'],price/100)
                self.assertEqual(item['priceUsd'],controls[name]['priceUsd'])
                self.assertEqual(item['leftUsd'],left/100)
                self.assertIs(item['excluded'],left<0)
                self.assertTrue(item['excluded'])

    def test_most_favourable_case(self):
        self.assertEqual(self.data['bestCouponBeforeHarnessStorageUsd'],285.66)
        self.assertEqual(300000-41629-20995-208810,28566)
        best = max(self.rows,key=lambda r:r['stretchRoomUsd'])
        self.assertEqual(key(best),(45.72,1,129.90))
        self.assertEqual(best['stretchRoomUsd'],2068.87)
        for n,expected in [(1,-19.23),(2,-194.22),(3,-369.21)]:
            closest = max(c['leftUsd'] for r in self.rows if r['sizes']==n for c in r['comparisons'])
            self.assertEqual(closest,expected)


if __name__=='__main__':
    unittest.main()
