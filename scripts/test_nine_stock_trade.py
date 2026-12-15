"""Independently scale capacity labels and check whole-stock price transitions."""
import json
from math import pi
from pathlib import Path
import unittest

from scripts import nine_stock_trade as study


ROOT = Path(__file__).resolve().parents[1]
LENGTHS = [10,20,40,45.72,50]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


class StockTrade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.rows = cls.data['rows']
        cls.baseline = read('nine-line-cost')

    def test_archive_and_scope(self):
        self.assertEqual(self.data,study.read(study.OUTPUT))
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['paidUsd'],416.29)
        self.assertEqual(self.data['labelOrder'],[r['name'] for r in read('nine-packspace')['examples']])
        for k in ('physicalFit','requiredM','completeNewUsd','completeProjectUsd'):
            self.assertIsNone(self.data[k])

    def test_inventory_and_cost(self):
        self.assertEqual([r['carriedM'] for r in self.rows],LENGTHS)
        for r in self.rows:
            length = r['carriedM']
            stock = 45.72 if length<=45.72 else 60.96
            self.assertEqual(r['stockM'],stock)
            self.assertAlmostEqual(r['lineKg'],length*82/1000)
            prior, = [p for p in self.baseline['costs'] if p['carriedM']==min(stock,50)]
            self.assertEqual(r['productPageDrive'],prior['productPageDrive'])
            for key in ('lineUsd','listedNewUsd','listedWithPaidUsd','preferredRoomUsd','stretchRoomUsd'):
                self.assertEqual(r[key],prior[key])
            # Change the whole stock item once. No cost credit for unused length.
            new = 206905 if stock==60.96 else 206905-27495+20995
            self.assertEqual(r['listedNewUsd'],new/100)
            self.assertEqual(r['listedWithPaidUsd'],(new+41629)/100)
            self.assertEqual(r['productPageDrive']['listedWithPaidUsd'],(new+41629+15166)/100)

    def test_maximum_reserve_and_direct_label_ratios(self):
        paid = self.baseline['rows']
        shortest = min(r['minPaidM'] for r in paid)
        longest = max(r['maxPaidM'] for r in paid)
        examples = read('nine-packspace-inputs')['examples']
        self.assertEqual([(r['litres'],r['metres'],r['diameterMm']) for r in examples],
                         [(15,45,11),(30,115,11),(29,76,11)])
        old = {r['carriedM']:r for r in read('nine-volume')['rows']}
        for r in self.rows:
            length = r['carriedM']
            self.assertGreater(length,2*longest)
            outside = length-2*shortest
            self.assertAlmostEqual(r['idealL'],1000*pi*.0055**2*outside)
            if length in old:
                self.assertAlmostEqual(r['idealL'],old[length]['maxReserveL'])
            for amount,item in zip(r['labelL'],examples,strict=True):
                self.assertAlmostEqual(amount,outside*item['litres']/item['metres'])

    def test_label_counts(self):
        fifty, = [r for r in read('nine-volume')['rows'] if r['carriedM']==50]
        sweep = read('nine-sweep-map')
        caps = [fifty['maxReserveL'],11.64,15.,sweep['common']['solution']['box']['litres'],
                sweep['withoutContainment']['solution']['box']['litres']]
        self.assertEqual(self.data['limitsL'],caps)
        expected = [[3,3,3,0,3],[1,3,3,0,0],[0,2,3,0,0],[0,1,2,0,0],[0,1,2,0,0]]
        for row,counts in zip(self.rows,expected,strict=True):
            self.assertEqual(row['counts'],counts)
            self.assertEqual(counts,[sum(v<=cap for v in row['labelL']) for cap in caps])


if __name__=='__main__':
    unittest.main()
