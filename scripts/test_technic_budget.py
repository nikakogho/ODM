"""Check equivalent height subsets and compare partial prices in cents."""
import json
import unittest

from scripts import technic_budget as study


def read(name):
    return json.loads((study.ROOT/'project'/(name+'.json')).read_bytes())


class TechnicBudget(unittest.TestCase):
    def test_sources(self):
        result = read('technic-budget')
        self.assertEqual(result,study.report())
        self.assertEqual(result['paidUsd'],416.29)
        for k in ('installedKg','completeProjectUsd','completeNewUsd','fitVerified'):
            self.assertIsNone(result[k])
        specs = read('technic-inputs')
        self.assertEqual(specs['model'],'W0063BB')
        self.assertEqual([r['item'] for r in specs['sizes'].values()],[449381,449382,449383])
        self.assertEqual([r['grams'] for r in specs['sizes'].values()],[None,1725,None])
        self.assertEqual(specs['maximumRatedLoadKg'],150)
        chart = read('harness-height')['charts']['expert']
        self.assertEqual(chart['limits_mm'],{s:[10*h for h in r['statureCm']]
                                            for s,r in specs['sizes'].items()})

    def test_stock_and_cash(self):
        old = {(r['rope'],r['count']):r for r in read('fit-budget')['rows'] if r['family']=='EXPERT'}
        rows = read('technic-budget')['rows']
        self.assertEqual(len(rows),9)
        for r in rows:
            n = r['count']
            prev = old[r['rope'],n]
            self.assertEqual((r['outside'],r['sizes']),(prev['outside'],prev['sizes']))
            self.assertEqual(r['outside']+r['unresolved'],5428)
            self.assertAlmostEqual(r['stockUsd'],174.99*n)
            self.assertEqual(r['savedVsExpertUsd'],145*n)
            self.assertAlmostEqual(r['listedNewUsd']+416.29,r['listedWithPaidUsd'])
            self.assertAlmostEqual(r['listedNewUsd']+299.72,r['withHoldingNewUsd'])
            self.assertAlmostEqual(r['withHoldingNewUsd']+416.29,r['withHoldingPaidUsd'])
            self.assertAlmostEqual(r['withHoldingPaidUsd']+r['holdingRoomUsd'],2000)
            self.assertAlmostEqual(r['withHoldingPaidUsd']+r['stretchRoomUsd'],3000)
            if n==3:
                self.assertEqual(r['outside'],11)
                self.assertEqual(old[r['rope'],2]['outside'],403)
                self.assertAlmostEqual(old[r['rope'],2]['withHoldingPaidUsd']-r['withHoldingPaidUsd'],115.01)
                if r['rope']=='regular':
                    self.assertEqual((r['withHoldingPaidUsd'],r['stretchRoomUsd']),(2437.26,562.74))
