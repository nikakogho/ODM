"""Check the signed samples independently of the deployment reconstruction."""
import json
import unittest

from scripts import nine_inventory_runs as n


class Inventory(unittest.TestCase):
    data = n.read(n.OUTPUT)
    rows = data['rows']

    def test_coverage(self):
        self.assertEqual(self.data['sources'],n.sources())
        self.assertCountEqual([(r['shape'],r['kg'],r['stepMs']) for r in self.rows],
                              [(s,k,t) for s,k in n.GRID for t in (.25,.5)])
        for r in self.rows:
            stopped = (r['shape'],r['kg'])==('tall',120)
            self.assertEqual(r['stop'],'No unique final equilibrium' if stopped else None)
            self.assertEqual(r['endS'],22 if stopped else 24)
            self.assertEqual(r['boundedThroughS'],12 if stopped else 24)
            self.assertEqual(r['samples'],482 if stopped else 601)
            self.assertEqual(r['fullBothSwingUpperM'] is None,stopped)
            self.assertLess(r['tickLowerM'],r['minPaidM'])
            self.assertGreater(r['tickUpperM'],r['maxPaidM'])
            self.assertAlmostEqual(r['swingM'],r['maxPaidM']-r['minPaidM'])
            self.assertAlmostEqual(r['bothSwingM'],2*r['swingM'])

    def test_cross_run_and_individual(self):
        old = n.read(n.BASE)['rows']
        self.assertAlmostEqual(self.data['oldPairSpanM'],
            2*(max(r['maxPaidM'] for r in old)-min(r['minPaidM'] for r in old)))
        for r in self.rows:
            if r['shape']=='short':
                ref, = [v for v in old if v['kg']==r['kg'] and v['dt']*1000==r['stepMs']]
                self.assertAlmostEqual(ref['startPaidM'],r['startPaidM'],places=12)
            if r['stop']:
                self.assertGreater(r['bothSwingM'],self.data['oldPairSpanM'])
        self.assertGreater(self.data['completedPairSpanM'],1.377)
        self.assertLess(self.data['completedPairSpanUpperM'],1.378)
        self.assertGreater(self.data['sampledPairSpanM'],1.379)
        for key in ('fullPairSpanUpperM','requiredInventoryM','requiredReserveM','physicalFit'):
            self.assertIsNone(self.data[key])

    def test_absolute_22_second_anchor(self):
        if not (n.ROOT/'tmp/row-motion/revised-250.json').exists():
            self.skipTest('Local archives not installed')
        self.assertEqual(n.report(),self.data)
        for r in self.rows:
            folder,_ = n.GRID[r['shape'],r['kg']]
            path = n.ROOT/f"tmp/{folder}/revised-{round(r['stepMs']*1000)}.json"
            raw = json.loads(path.read_bytes())
            result = raw['result']
            trace = raw['ascent']['trace']
            if result['trip']:
                back = result['trip']['trace']
                start = (result['observed']['paidMm']+back[220]['actualMm'])/1000
                trace = trace+back
            else:
                # At one second the first ramp has reached the matched value.
                self.assertEqual(trace[40]['s'],1.)
                start = raw['target']['matchM']+trace[40]['requestMm']/1000
            paid = [start-x['actualMm']/1000 for x in trace]+[result['observed']['paidMm']/1000]
            self.assertAlmostEqual(start,r['startPaidM'],places=12)
            self.assertAlmostEqual(min(paid),r['minPaidM'],places=12)
            self.assertAlmostEqual(max(paid),r['maxPaidM'],places=12)


if __name__=='__main__':
    unittest.main()
