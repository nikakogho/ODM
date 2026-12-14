"""Check path identity, matched coverage, near misses and the two-step startup."""
import unittest

import numpy as np

from scripts import end_routes as e, high_start as h


class RouteChecks(unittest.TestCase):
    def test_grid(self):
        d = e.READ(e.OUTPUT)
        self.assertEqual(d['sources'],e.sources())
        self.assertEqual(d['tested'],len(e.GRID))
        self.assertEqual(len(e.GRID),252)
        self.assertEqual(len(d['endpoints']),3)
        for v in d['endpoints']:
            self.assertEqual([v['inside'],v['within10'],v['within30']],[0,0,0])
            self.assertGreater(v['min'],30)
        for small,large in zip(d['all'],d['priority'],strict=True):
            self.assertTrue(set(small)<set(large)<=set(range(252)))
        common = set.intersection(*map(set,d['all']))
        self.assertEqual(common,{24,30})
        for kg,c in d['cases'].items():
            self.assertEqual(c['scenes'],100984)
            ref = e.READ(e.previous.OUTPUT)['cases']['450'][kg]
            self.assertEqual(c['control'],ref['matched'])
            self.assertEqual(common,{v['id'] for v in c['rows']})
            for r in c['rows']:
                self.assertEqual(r['point'],list(e.GRID[r['id']]))
                self.assertEqual(r['matched'],c['control'])
                self.assertEqual(r['standing'],13)
                self.assertEqual(r['still'],13+ref['otherScenes'])
                for k in ['lost','gained','otherBody','crossings','stillCrossings']:
                    self.assertEqual(r[k],0)
                self.assertEqual(r['within'],sorted(r['within']))
                self.assertGreater(min(r['armGapMm']),0)
                for count,margin in zip(r['within'],[5,10,20,30],strict=True):
                    self.assertEqual(count>0,min(r['armGapMm'])<=margin)
            short,long = c['rows']
            self.assertGreater(min(short['armGapMm']),min(long['armGapMm']))
            self.assertLess(short['longMm'],long['shortMm'])
            self.assertLess(short['within'][1],long['within'][1])
            self.assertGreater(short['within'][2],long['within'][2])

    def test_settling(self):
        d = h.READ(h.OUTPUT)
        self.assertEqual(d['sources'],h.sources())
        self.assertEqual(len(d['rows']),6)
        for kg in [60,120]:
            low,a,b = [v for v in d['rows'] if v['kg']==kg]
            self.assertIn(low,h.READ(h.prior.OUTPUT)['rows'])
            self.assertEqual([a['settleMs'],b['settleMs']],[1,.5])
            for v in (a,b):
                self.assertEqual(v['riseMm'],450)
                self.assertEqual(v['sampleCount'],201)
                self.assertTrue(v['ready'] and all(v['gates'].values()))
                self.assertEqual(v['startFault'],'NONE')
                self.assertEqual(v['zeroSamples'],0)
                self.assertLess(v['wrenchError'],1e-7)
                self.assertGreater(min(v['loads']),0)
                self.assertEqual(v['weightN'],low['weightN'])
                self.assertLess(v['driftMm'],.14)
                np.testing.assert_allclose(v['eyeM'],v['referenceM'],atol=.00014,rtol=0)
                self.assertEqual(v['ends'],low['ends'])
                self.assertEqual(v['static'],dict(low['static'],riseMm=450))
            np.testing.assert_allclose(a['loads'],b['loads'],rtol=0,atol=1e-7)
