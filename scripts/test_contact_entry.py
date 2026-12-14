"""Cross-check retained contact failures, sample provenance and settling gates."""
from itertools import product
import unittest

import numpy as np

from scripts import contact_entry as study


class DirectEntry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.READ(study.OUTPUT)
        cls.grid = {(r['mode'],r['kg'],r['dt']):r for r in cls.data['rows']}

    def test_rule(self):
        self.assertTrue(study.acceptable([1,1,9,9],False))
        self.assertFalse(study.acceptable([1,1,9,9],True))
        self.assertFalse(study.acceptable([0,4,8,8],False))
        self.assertFalse(study.acceptable([.9,1,9,9],False))

    def test_frozen_starts(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['plan'],study.PLAN)
        self.assertEqual(len(self.data['rows']),18)
        self.assertEqual(set(self.grid),set(product(['reference','allocated'],[60,90,120],[.001,.0005,.00025])))
        old = study.READ(study.prior.OUTPUT)
        endpoint = study.READ(study.mid.source.OUTPUT)
        mid = study.READ(study.mid.OUTPUT)
        for (mode,kg,dt),r in self.grid.items():
            if kg==90:
                h = mid['starts'][mode]['inputHash']
                source = [a for a in mid['rows'] if a['variant']=='predicted' and a['mode']==mode]
            else:
                start, = [s for s in old['starts'] if (s['kg'],s['mode'])==(kg,mode)]
                h = start['inputHash']
                source = [a for a in endpoint['rows'] if a['variant']=='translated'
                          and (a['kg'],a['mode'])==(kg,mode)]
            self.assertEqual(h,r['inputHash'])
            self.assertEqual({a['offsetMm'] for a in source},{r['offsetMm']})
            self.assertTrue(all(a['passed'] for a in source))
            # No approach velocity at the reconstructed start. Each spring contributes 3.75 N/mm.
            expected = np.repeat(np.maximum(0,r['depthMm'])*3.75,2)
            np.testing.assert_allclose(r['startN'],expected,rtol=0,atol=1e-8)
            self.assertEqual(r['startGood'],study.acceptable(r['startN'],False))

    def test_timing_and_forces(self):
        for (mode,kg,dt),r in self.grid.items():
            self.assertEqual(r['calls'],round(4/dt)*5+14)
            self.assertEqual(r['ready'],all(r['gates'].values()))
            self.assertEqual(r['continuous'],r['badChecks']==0 and r['ready'])
            self.assertEqual(r['lateHold'],r['tailBadChecks']==0 and r['ready'])
            self.assertLess(r['maxPowerError'],1e-9)
            self.assertEqual(len(r['lossTicks']),len(r['lossReasons']))
            a = np.array(r['samples'])
            self.assertEqual(list(a[:,0]),list(range(0,501,5))+list(range(550,4001,50)))
            np.testing.assert_allclose(a[0,1:],np.reshape(r['startN'],(2,2)).sum(axis=1),atol=1e-5)
            self.assertTrue(np.all(a[:,1:]>=0))
            if r['lateHold']:
                self.assertGreater(r['lastMinPointN'],0)
                self.assertGreaterEqual(r['lastMinShare'],.1)
                tail = a[a[:,0]>=3000,1:]
                self.assertGreaterEqual((tail.min(axis=1)/tail.sum(axis=1)).min()+1e-6,r['lastMinShare'])
            self.assertGreaterEqual(r['peakRowN'],r['peakStateRowN'])
            self.assertAlmostEqual(r['peakRowN'],r['peakPointN']*2,places=6)
            self.assertGreaterEqual(r['peakStateRowN']+1e-5,a[:,1:].max())
            self.assertGreaterEqual(r['peakWallN'],r['peakRowN'])
            self.assertEqual(r['continuous'],kg==120 and mode=='reference')
            self.assertTrue(r['lateHold'])
            self.assertFalse(r['lossTicks'])
            self.assertEqual(r['badAfterFirst'],0)
            self.assertLessEqual(r['firstTouchTick'],r['firstGoodTick'])
            if not r['continuous']:
                self.assertEqual(r['lastBadTick']+1,r['firstGoodTick'])
            fine = self.grid[mode,kg,.00025]
            for key in ('firstGoodTick','firstTouchTick'):
                self.assertLessEqual(abs(fine[key]*.00025-r[key]*dt),.00101)
