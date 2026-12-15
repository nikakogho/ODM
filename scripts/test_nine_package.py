"""Check the joint drive and power budget against each original cost subtotal."""
from decimal import Decimal
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest

from scripts import nine_package as study


ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_bytes())


def cents(value):
    return round(100*value)


class PackageBudget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(study.OUTPUT)
        cls.rows = {(r['rope'], r['count'], r['measurement']): r for r in cls.data['rows']}
        cls.prior = read('project/nine-cost-room.json')

    def test_archive_and_matrix(self):
        self.assertEqual(self.data, study.report())
        self.assertEqual(self.data['sources'], study.sources())
        for path, digest in self.data['sources'].items():
            self.assertEqual(sha256((ROOT / path).read_bytes()).hexdigest(), digest, path)
        self.assertEqual(len(self.data['rows']), 16)
        self.assertCountEqual(self.rows, product(('regular','sale'), range(4), (False,True)))
        for key in ('completePackageUsd','completeProjectUsd','completeNewUsd','compatible'):
            self.assertIsNone(self.data[key])
        for r in self.rows.values():
            self.assertIs(type(r['measurement']), bool)

    def test_same_ceiling_from_either_drive(self):
        for (rope,n,measurement), row in self.rows.items():
            with self.subTest(rope=rope, count=n, measurement=measurement):
                # Only the listed shared items remain. An unpriced custom harness
                # is still an omission when no stock sizes are substituted.
                line = 27495 if rope=='regular' else 21996
                retained = 87277 + 25800 + line + n*17499 + (15500 if measurement else 0)
                total = retained + 41629
                self.assertEqual(row['retainedNewUsd'], retained/100)
                self.assertEqual(row['retainedWithPaidUsd'], total/100)
                self.assertEqual(row['preferredRoomUsd'], (200000-total)/100)
                self.assertEqual(row['stretchRoomUsd'], (300000-total)/100)
                bases = [p for p in self.prior['rows'] if p['rope']==rope and p['count']==n]
                self.assertCountEqual([p['drive'] for p in bases], ['replacement','reuse'])
                for base in bases:
                    scenario = base['withMeasurement'] if measurement else base
                    removed = cents(base['driveUsd']) + cents(self.prior['powerUsd'])
                    self.assertEqual(cents(scenario['listedNewUsd'])-removed, retained)
                    self.assertEqual(cents(scenario['listedWithPaidUsd'])-removed, total)
                    for key in ('preferredRoomUsd','stretchRoomUsd'):
                        self.assertEqual(cents(scenario[key])+removed, cents(row[key]))

    def test_prices_and_signed_balances(self):
        geared = read('project/geared-inputs.json')
        fx = geared['fx']
        usd_per_inr = Decimal(fx['usdPerEur']) / Decimal(fx['inrPerEur'])
        unbranded = read('project/price-inputs.json')['integrated']
        compact = read('project/system-inputs.json')['compact']
        self.assertIsNone(compact['batteryUsd'])
        self.assertIsNone(unbranded['batteryIncluded'])
        prices = {
            'RS04 with priced pack': 35834+30499,
            'Reuse with priced pack': 47998+30499,
            'ACE-51': 2*cents(compact['bareUsd']),
            'Unbranded': 2*cents(unbranded['unitUsd']),
            'Unbranded coupon': 2*cents(unbranded['discountedUsd']),
        }
        prices.update({r['name']: 2*cents(r['listingUsd'])
                       for r in read('project/drive-inputs.json')['commercial']})
        prices.update({r['seller']: cents(2*r['inr']*usd_per_inr) for r in geared['units']})
        prices.update({r['id']: 2*cents(r['usd']) for r in geared['gears']})
        self.assertEqual(len(prices), 12)
        for row in self.rows.values():
            self.assertCountEqual([r['key'] for r in row['comparisons']], prices.keys())
            for item in row['comparisons']:
                price = prices[item['key']]
                self.assertEqual(item['priceUsd'], price/100, item['key'])
                left = cents(row['stretchRoomUsd']) - price
                self.assertEqual(item['leftUsd'], left/100)
                self.assertIs(item['excluded'], left<0)
                merged = left + 87277 + 25800
                self.assertEqual(item['mergedLeftUsd'], merged/100)
                self.assertIs(item['mergedExcluded'], merged<0)

    def test_best_discounts_and_both_credits(self):
        self.assertEqual(self.rows['regular',1,False]['preferredRoomUsd'], 3)
        self.assertEqual(self.rows['regular',2,True]['stretchRoomUsd'], 673.01)
        self.assertEqual(self.rows['regular',3,False]['stretchRoomUsd'], 653.02)
        self.assertEqual(self.rows['sale',3,False]['stretchRoomUsd'], 708.01)
        for n,measured,expected in [(0,False,275.65), (1,False,100.66), (2,False,-74.33),
                                    (1,True,-54.34)]:
            cases = self.rows['sale',n,measured]['comparisons']
            coupon, = [r for r in cases if r['key']=='Unbranded coupon']
            self.assertTrue(coupon['excluded'])
            self.assertEqual(coupon['mergedLeftUsd'], expected)
            self.assertIs(coupon['mergedExcluded'], expected<0)


if __name__=='__main__':
    unittest.main()
