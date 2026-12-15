"""Reconcile paired storage and nominal harness stock before testing package prices."""
from itertools import product
import json
from pathlib import Path
import unittest

from scripts import nine_package_room as study


ROOT = Path(__file__).resolve().parents[1]
REPLACEMENT = 'RS04 with priced pack'
REUSE = 'Reuse with priced pack'
PRODUCT = 'RS04 product page with priced pack'


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def cents(amount):
    return round(100*amount)


class PackageRoom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.rows = cls.data['rows']
        cls.index = {(r['stockM'],r['sizes'],r['storagePairUsd']):r for r in cls.rows}

    def test_archive_and_scope(self):
        self.assertEqual(self.data,read('nine-package-room'))
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['paidUsd'],416.29)
        for k in ('completePackageUsd','completeProjectUsd','completeNewUsd','compatible'):
            self.assertIsNone(self.data[k])
        self.assertEqual(len(self.rows),18)
        self.assertCountEqual(self.index,product((45.72,60.96),(1,2,3),(129.90,169.90,248)))

    def test_comparison_preserves_drive_mismatch(self):
        model = self.data['evidence']
        self.assertEqual((model['modeledRatio'],model['modeledAh']),(16,9))
        self.assertEqual((model['pricedRatio'],model['pricedAh']),(9,5))
        self.assertIsNone(model['matchedSignedResponse'])
        self.assertIs(model['egl34RectangularFit'],False)
        record, = [r for r in read('nine-duty')['rows']
                   if r['kg']==model['wearerKg'] and r['dt']==model['stepS']]
        for key,value in model['oneSideReturn'].items():
            self.assertEqual(value,record['returnPhase'][key])

    def test_rebuild_retained_costs(self):
        paid = sum(cents(r['paid']) for r in read('budget')['inventory'])
        self.assertEqual(paid,41629)
        one_bag = read('nine-stock-budget')['rows']
        for (stock,count,pair),row in self.index.items():
            with self.subTest(stock=stock,count=count,pair=pair):
                line = 20995 if stock==45.72 else 27495
                new = 87277+25800+line+17499*count+cents(pair)
                total = new+paid
                self.assertEqual(row['harnessUsd'],17499*count/100)
                self.assertEqual(row['retainedNewUsd'],new/100)
                self.assertEqual(row['retainedWithPaidUsd'],total/100)
                self.assertEqual(row['siteKnownWithPaidUsd'],total/100)
                self.assertIsNone(row['siteCostUsd'])
                self.assertEqual(row['preferredRoomUsd'],(200000-total)/100)
                self.assertEqual(row['stretchRoomUsd'],(300000-total)/100)
                # Both historical drive prices cancel after removing the drive
                # and battery. The earlier ledger already includes one bag.
                controls = [r for r in one_bag if (r['stockM'],r['sizes'],r['measurementUsd'],
                            r['storageUsd'])==(stock,count,0,pair/2)]
                self.assertCountEqual([r['driveUsd'] for r in controls],[358.34,510])
                for base in controls:
                    removed = cents(base['driveUsd'])+30499
                    self.assertEqual(cents(base['listedNewUsd'])-removed+cents(pair/2),new)

    def test_all_price_sensitivities(self):
        old = read('nine-package')['rows'][0]['comparisons']
        prices = {r['key']:cents(r['priceUsd']) for r in old}
        prices[PRODUCT] = cents(read('nine-thermal')['price']['pairUsd'])+30499
        self.assertEqual(len(prices),13)
        self.assertEqual([prices[k] for k in (REPLACEMENT,REUSE,PRODUCT)],[66333,78497,81499])
        for row in self.rows:
            self.assertCountEqual([c['key'] for c in row['comparisons']],prices.keys())
            for c in row['comparisons']:
                price = prices[c['key']]
                self.assertEqual(c['priceUsd'],price/100)
                left = 300000-cents(row['retainedWithPaidUsd'])-price
                self.assertEqual(c['leftUsd'],left/100)
                self.assertIs(c['excluded'],left<0)

    def test_two_size_controls_and_thresholds(self):
        for ref in read('nine-split-budget')['rows']:
            row = self.index[ref['stockM'],2,ref['pairUsd']]
            cases = {r['key']:r for r in row['comparisons']}
            self.assertEqual(cases[REPLACEMENT]['leftUsd'],ref['twoSizes']['stretchRoomUsd'])
            self.assertEqual(cases[PRODUCT]['leftUsd'],ref['twoSizesProductPageDrive']['stretchRoomUsd'])
        self.assertTrue(all(r['preferredRoomUsd']<0 for r in self.rows))
        limits = [r['stretchRoomUsd'] for r in self.rows]
        self.assertEqual((min(limits),max(limits)),(405.02,938.10))
        for name,expected in ((REPLACEMENT,[6,3,0]),(REUSE,[5,0,0]),(PRODUCT,[5,0,0])):
            counts = [sum(not c['excluded'] for r in self.rows if r['sizes']==n
                          for c in r['comparisons'] if c['key']==name) for n in (1,2,3)]
            self.assertEqual(counts,expected)


if __name__=='__main__':
    unittest.main()
