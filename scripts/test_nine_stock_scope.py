"""Check storage projections against each archived run and geometric limit."""
import json
from math import pi, prod
from pathlib import Path
import unittest

from scripts import nine_stock_scope as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


class StockScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.rows = cls.data['rows']
        cls.runs = read('nine-inventory-runs')['rows']

    def test_trace_coverage(self):
        self.assertEqual(self.data,read('nine-stock-scope'))
        self.assertEqual(self.data['sources'],study.sources())
        for k in ('requiredM','requiredReserveM','physicalFit','installedL'):
            self.assertIsNone(self.data[k])
        self.assertEqual([r['carriedM'] for r in self.rows],[10,20,32,50])
        completed = [r for r in self.runs if not r['stop']]
        stopped = [r for r in self.runs if r['stop']]
        self.assertEqual((len(completed),len(stopped)),(8,2))
        for r in completed:
            self.assertEqual((r['endS'],r['boundedThroughS']),(24,24))
        for r in stopped:
            self.assertEqual((r['shape'],r['kg'],r['endS'],r['boundedThroughS']),('tall',120,22,12))
            self.assertIsNone(r['fullBothSwingUpperM'])
        self.assertIsNone(read('nine-inventory-runs')['fullPairSpanUpperM'])
        for r in self.rows:
            self.assertIsNone(r['allTicksUpperL'])

    def test_max_over_individual_runs(self):
        labels = read('nine-packspace-inputs')['examples']
        self.assertEqual([(r['litres'],r['metres'],r['diameterMm']) for r in labels],
                         [(15,45,11),(30,115,11),(29,76,11)])
        # Calculate litres directly from label capacity per metre, independently
        # of the nominal cylinder. Each trace represents one of two equal spans.
        rates = [pi*.0055**2*1000,15/45,30/115,29/76]
        for row in self.rows:
            length = row['carriedM']
            for rate,sampled,bounded,complete in zip(rates,row['sampledL'],row['boundedL'],
                                                      row['completeL'],strict=True):
                readings,known,full = [],[],[]
                for run in self.runs:
                    values = [rate*(length-2*run[k]) for k in ('minPaidM','maxPaidM','reading22M')]
                    readings.extend(values)
                    known.extend(values)
                    known.append(rate*(length-2*run['tickLowerM']))
                    if not run['stop']:
                        full.append(rate*(length-2*run['tickLowerM']))
                self.assertAlmostEqual(sampled,max(readings))
                self.assertAlmostEqual(bounded,max(known))
                self.assertAlmostEqual(complete,max(full))
                self.assertLess(complete,sampled)
                self.assertLess(sampled,bounded)

    def test_limits_and_counts(self):
        witness = read('nine-box-witness')['box']
        bounds = read('nine-map-bound')['rows']
        split = read('nine-map-split')
        cells = prod(b-a for a,b in zip(witness['lo'],witness['hi'],strict=True))
        self.assertAlmostEqual(cells*split['stepMm']**3/1e6,witness['litres'])
        single = min(r['maxLitres'] for r in bounds if r['cohort']=='combined')
        double, = {r['maxLitres'] for r in split['rows'] if r['shape']=='common'}
        limits = [witness['litres'],single,double]
        for expected,actual in zip(limits,self.data['limitsL'],strict=True):
            self.assertAlmostEqual(expected,actual,places=10)
        counts = [[3,3,3],[0,0,3],[0,0,1],[0,0,0]]
        for row,expected in zip(self.rows,counts,strict=True):
            self.assertEqual(row['counts'],expected)
            self.assertEqual(row['counts'],[sum(v<=cap for v in row['sampledL'][1:]) for cap in limits])
            for cap,room in zip(limits,row['sampledRoomL'],strict=True):
                for used,left in zip(row['sampledL'],room,strict=True):
                    self.assertAlmostEqual(cap,used+left)


if __name__=='__main__':
    unittest.main()
