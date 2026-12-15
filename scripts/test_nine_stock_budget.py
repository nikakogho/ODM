"""Offline checks for the full matrix of partial project subtotals."""
from itertools import product
import json
from pathlib import Path
import unittest

from scripts import nine_stock_budget as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def key(row):
    return tuple(row[k] for k in ('stockM','driveUsd','sizes','measurementUsd','storageUsd'))


class StockBudget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = study.report()
        cls.rows = cls.result['rows']
        cls.index = {key(row):row for row in cls.rows}

    def test_archive_and_matrix(self):
        self.assertEqual(self.result,read('nine-stock-budget'))
        self.assertIsNone(self.result['completeProjectUsd'])
        self.assertEqual(self.result['paidUsd'],416.29)
        self.assertEqual(len(self.rows),128)
        self.assertCountEqual(map(key,self.rows),
                              product((45.72,60.96),(358.34,510),range(4),(0,155),(0,64.95,84.95,124)))

    def test_partial_totals_from_line_items(self):
        # Work in integer cents. Each optional price appears at most once.
        paid = sum(round(item['paid']*100) for item in read('budget')['inventory'])
        self.assertEqual(paid,41629)
        for r in self.rows:
            stock,drive,n,measurement,storage = key(r)
            with self.subTest(case=key(r)):
                line = 20995 if stock==45.72 else 27495
                new = 87277+25800+30499+line+round(100*drive)+17499*n
                new += round(100*measurement)+round(100*storage)
                total = new+paid
                self.assertEqual(r['listedNewUsd'],new/100)
                self.assertEqual(r['listedWithPaidUsd'],total/100)
                self.assertEqual(r['preferredRoomUsd'],(200000-total)/100)
                self.assertEqual(r['stretchRoomUsd'],(300000-total)/100)

    def test_reference_subsets(self):
        # The two shorter carried amounts in #542 buy identical stock.
        for old in read('nine-line-cost')['costs']:
            for drive,base in ((358.34,old),(510,old['productPageDrive'])):
                row = self.index[old['stockM'],drive,0,0,0]
                for field in ('listedNewUsd','listedWithPaidUsd','preferredRoomUsd','stretchRoomUsd'):
                    self.assertEqual(row[field],base[field])
        for old in read('nine-cost-room')['rows']:
            if old['drive']=='replacement' and old['rope']=='regular':
                for extra,base in ((0,old),(155,old['withMeasurement'])):
                    row = self.index[60.96,358.34,old['count'],extra,0]
                    self.assertEqual(row['listedWithPaidUsd'],base['listedWithPaidUsd'])
        for example in read('nine-packspace')['examples']:
            row = self.index[60.96,358.34,0,0,example['usd']]
            self.assertEqual(row['listedWithPaidUsd'],example['oneBag']['listedWithPaidUsd'])

    def test_single_avao_is_standalone(self):
        cases = self.result['singleAvao']
        self.assertCountEqual([(r['stockM'],r['driveUsd']) for r in cases],
                              product((45.72,60.96),(358.34,510)))
        old, = [r for r in read('fit-budget')['rows']
                if (r['family'],r['count'],r['rope'])==('AVAO',1,'regular')]
        self.assertEqual(old['stockUsd'],579.95)
        for row in cases:
            base = self.index[row['stockM'],row['driveUsd'],0,0,0]
            new = round(100*base['listedNewUsd'])+57995
            self.assertEqual(row['listedNewUsd'],new/100)
            self.assertEqual(row['listedWithPaidUsd'],(new+41629)/100)
            self.assertEqual(row['stretchRoomUsd'],(300000-new-41629)/100)
        self.assertEqual(min(r['listedWithPaidUsd'] for r in cases),3000.29)

    def test_signed_thresholds(self):
        totals = [r['listedWithPaidUsd'] for r in self.rows]
        self.assertEqual((min(totals),max(totals)),(2420.34,3440.97))
        self.assertEqual(sum(v<=2000 for v in totals),0)
        self.assertEqual(sum(v<=3000 for v in totals),75)
        self.assertEqual(max(v for v in totals if v<=3000),2990.32)
        self.assertEqual(min(v for v in totals if v>3000),3006.93)
        self.assertEqual(self.index[45.72,510,2,0,84.95]['stretchRoomUsd'],-6.93)
        self.assertEqual(self.index[45.72,358.34,2,155,64.95]['stretchRoomUsd'],9.73)


if __name__=='__main__':
    unittest.main()
