"""Cross-check the remaining allowances directly from retained items."""
from itertools import product
import json
import unittest

from scripts import basket_limits as b


class Basket(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((b.ROOT/b.OUTPUT).read_bytes())
        cls.stock = cls.data['stock']

    def test_recompute(self):
        self.assertEqual(b.report(),self.data)
        self.assertEqual(len(self.stock),6)
        self.assertEqual([r['minimum'] for r in self.stock],[1,3,None,1,2,2])
        self.assertEqual([r['minimumWithCells'] for r in self.stock],
                         [[2,2],[3,None],[None,None],[1,1],[2,2],[3,3]])
        for key in ['completeKg','completeUsd','compatible']:
            self.assertIsNone(self.data[key])

    def test_other_sizes_not_assigned_ml_mass(self):
        self.assertEqual(self.stock[5]['wornGrams'],{'S':None,'M/L':2110,'XL':None})
        self.assertEqual(self.stock[1]['wornGrams'],{'0':1935,'2':2075})
        self.assertEqual(self.stock[3]['partialKg'],[32.10934,32.30934])
        self.assertEqual(self.stock[5]['noLineKg'],[28.82934,29.02934])
        self.assertEqual(self.stock[3]['noSupportKg'],[28.65,28.85])
        self.assertEqual(self.stock[1]['partialKg'],[31.93434,32.27434])

    def test_from_retained_cost_and_mass(self):
        prices = {'brake':72710,'gear':47998,'limiter':25800}
        for r in self.stock:
            base = 41629+20995+r['count']*(31999 if r['harness']=='EXPERT' else 57995)
            self.assertEqual(round(r['withPaidUsd']*100),base+sum(prices.values()))
            self.assertEqual(round(r['listedNewUsd']*100),base+sum(prices.values())-41629)
            self.assertEqual(len({tuple(c['change']) for c in r['cases']}),7)
            for c in r['cases']:
                keep = prices.keys()-set(c['change'])
                cash = 200000-base-sum(prices[k] for k in keep)
                self.assertEqual(c['roomUsd'],cash/100)
                self.assertEqual(c['afterCellsUsd'],[(cash-28*n)/100 for n in [599,799]])
                mass = []
                for gear,g in product([5.2,5.4],r['wornGrams'].values()):
                    if g is None:
                        continue
                    weights = dict(gear=gear,limiter=4.96,brake=5.8)
                    mass.append(30-(7.3+3.45934+40*.082+g/1000+sum(weights[k] for k in keep)))
                self.assertEqual(c['roomKg'],[round(f(mass),5) for f in [min,max]])
                self.assertEqual(c['positive'],cash>0 and min(mass)>0)

    def test_no_credit_for_unknowns_or_zero_room(self):
        self.assertEqual(self.data['cells'],dict(examplesUsd=[167.72,223.72],maxKg=1.96,
                                                allowanceLeftAtMaxKg=.54,packPriceUsd=None))
        self.assertEqual(self.stock[4]['cases'][0]['roomUsd'],-4.2)
        self.assertEqual(self.stock[5]['cases'][3]['afterCellsUsd'],[-11.93,-67.93])
        groups = dict(one=dict(cents=1,mg=[1,2]))
        for cash,totals in [(-1,[1,1]),(0,[2,3]),(0,[1,4])]:
            self.assertFalse(b.limits(groups,cash,totals,1)[0]['positive'])
