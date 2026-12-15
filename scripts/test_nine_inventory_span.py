"""Independent length and volume conservation checks for the inventory sweep."""
from itertools import product
import json
from math import pi
from pathlib import Path
import unittest

from scripts import nine_inventory_span as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


class InventorySpan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.traces = read('nine-line-cost')['rows']
        cls.fifty, = [row for row in read('nine-volume')['rows'] if row['carriedM']==50]

    def test_combined_active_envelope(self):
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.traces],
                              product((60,120),(.00025,.0005)))
        low = 2*min(r['minPaidM'] for r in self.traces)
        high = 2*max(r['maxPaidM'] for r in self.traces)
        self.assertAlmostEqual(self.data['activeMinM'],low)
        self.assertAlmostEqual(self.data['activeMaxM'],high)
        self.assertAlmostEqual(self.data['swingM'],high-low)
        self.assertAlmostEqual(high-low,1.010489426069225)
        self.assertAlmostEqual(self.data['baselineAlwaysStoredM']+high,50)
        self.assertAlmostEqual(self.data['baselineMaxStoredM']+low,50)
        for trace in self.traces:
            self.assertLessEqual(2*(trace['maxPaidM']-trace['minPaidM']),high-low)

    def test_conservation_and_units(self):
        example = read('nine-sweep-map')['common']['solution']['box']['litres']
        bounds = read('nine-map-bound')['rows']
        ceiling = min(r['maxLitres'] for r in bounds if r['cohort']=='combined')
        limits = [example,ceiling,self.fifty['maxReserveL']]
        self.assertEqual(len(self.data['limitsL']),3)
        for actual,expected in zip(self.data['limitsL'],limits,strict=True):
            self.assertAlmostEqual(actual,expected,places=10)
        rates = [1000*pi*.0055**2,15/45,30/115,29/76]
        spans = [self.fifty['maxReserveL']-self.fifty['minReserveL']]
        for item in read('nine-packspace')['examples']:
            fifty, = [p for p in item['projects'] if p['carriedM']==50]
            spans.append(fifty['maxL']-fifty['minL'])
        self.assertEqual(len(self.data['rows']),4)
        for row,rate,span in zip(self.data['rows'],rates,spans,strict=True):
            self.assertAlmostEqual(row['litresPerM'],rate)
            self.assertAlmostEqual(row['swingL'],span)
            self.assertAlmostEqual(row['swingL'],rate*self.data['swingM'])
            self.assertAlmostEqual(row['baselineMaxL']-row['baselineMinL'],span)
            self.assertAlmostEqual(row['baselineMaxL']+rate*self.data['activeMinM'],50*rate)
            self.assertEqual(len(row['roomL']),3)
            for left,remaining,capacity in zip(row['roomL'],row['baselineRoomL'],limits,strict=True):
                self.assertAlmostEqual(left+span,capacity)
                self.assertAlmostEqual(remaining+row['baselineMaxL'],capacity)
                self.assertGreater(left,0)

    def test_scope(self):
        self.assertEqual(self.data,study.read(study.OUTPUT))
        self.assertEqual(self.data['sources'],study.sources())
        for key in ('requiredM','unavoidableReserveM','physicalFit','completeProjectUsd','completeNewUsd'):
            self.assertIsNone(self.data[key])


if __name__=='__main__':
    unittest.main()
