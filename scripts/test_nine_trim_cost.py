"""Cross-check pack substitutions against the paired-storage budget and box model."""
import json
from math import prod
from pathlib import Path
import unittest

from scripts import nine_trim_cost as study


ROOT = Path(__file__).resolve().parents[1]
PACKS = {'Wedge':(44299,(12,3.5,3.2)), 'Pocket Rocket X':(45499,(3,4.25,6.5))}


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def cents(usd):
    return round(100*usd)


class TrimCost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.base, = [r for r in read('nine-split-budget')['rows']
                     if (r['carriedM'],r['name'])==(10,'Petzl BUCKET 15')]

    def test_archive_and_scope(self):
        self.assertEqual(self.data,read('nine-trim-cost'))
        self.assertEqual(self.data['sources'],study.sources())
        self.assertCountEqual([r['name'] for r in self.data['rows']],PACKS.keys())
        for k in ('compatible','completeProjectUsd','physicalFit'):
            self.assertIsNone(self.data[k])

    def test_one_replaced_pack(self):
        paid = sum(cents(r['paid']) for r in read('budget')['inventory'])
        previous = cents(read('joint-inputs')['pack']['usd'])
        self.assertEqual((paid,previous),(41629,30499))
        self.assertEqual((self.data['paidUsd'],self.data['priorPackUsd']),(paid/100,previous/100))
        self.assertEqual((self.base['stockM'],self.base['pairUsd']),(45.72,129.90))
        # Prior spend, integrated drive pair, service pair, limiter pair,
        # one stock purchase, two harness sizes and two storage examples.
        retained = paid + 35834 + 87277 + 25800 + 20995 + 2*17499 + 2*6495
        self.assertEqual(retained,259523)
        self.assertEqual(retained+previous,cents(self.base['twoSizes']['listedWithPaidUsd']))
        self.assertEqual(self.data['otherWithPaidUsd'],retained/100)
        self.assertEqual(self.data['stretchPackRoomUsd'],(300000-retained)/100)
        for r in self.data['rows']:
            price,_ = PACKS[r['name']]
            delta = price-previous
            total = retained+price
            self.assertEqual(r['unitUsd'],price/100)
            self.assertEqual(r['deltaUsd'],delta/100)
            self.assertEqual(r['listedNewUsd'],(total-paid)/100)
            self.assertEqual(r['listedWithPaidUsd'],total/100)
            self.assertEqual(r['stretchRoomUsd'],(300000-total)/100)
            self.assertLess(r['stretchRoomUsd'],0)
            other = cents(self.base['twoSizesProductPageDrive']['listedWithPaidUsd'])+delta
            self.assertEqual(other,total+15166)
            self.assertEqual(r['pairDrivePageTotalUsd'],other/100)

    def test_nominal_envelope_ratios(self):
        old, = [r['mm'] for r in read('nine-boxes')['layouts']['flat']['items'] if r['key']=='power']
        self.assertEqual(old,[76.2,152.4,71.12])
        old_inches = prod(d/25.4 for d in old)
        for r in self.data['rows']:
            _,dimensions = PACKS[r['name']]
            self.assertAlmostEqual(r['powerBoxRatio'],prod(dimensions)/old_inches)
            self.assertGreater(r['powerBoxRatio'],1)


if __name__=='__main__':
    unittest.main()
