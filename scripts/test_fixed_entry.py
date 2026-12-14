"""Compare the two fixed geometry controls and reproduce their inputs."""
from copy import deepcopy
from itertools import product
import unittest

import numpy as np

from scripts import replay_entry as replay

study = replay.fixed
prior = study.entry.prior


class FixedLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.READ(study.OUTPUT)
        cls.grid = {(r['variant'],r['mode'],r['kg'],r['dt']):r for r in cls.data['rows']}
        cls.old = {(r['mode'],r['kg'],r['dt']):r for r in study.READ(study.reference.OUTPUT)['rows']}

    def test_eyes_and_frame(self):
        midpoint = set()
        fixed = study.READ(study.entry.mid.source.OUTPUT)['meanTips']
        with replay.inputs() as folders:
            for mode,folder in folders.items():
                center = study.entry.mid.config(folder,mode)
                keys = ['left_eye_lower_local_m','right_eye_lower_local_m']
                midpoint.add(tuple(tuple(center['geometry'][k]) for k in keys))
                for kg in (60,90,120):
                    cfg,tips,offset = study.entry.setup(folder,mode,kg)
                    np.testing.assert_allclose(np.subtract(tips,fixed),[[0,0,offset/1000]]*2,rtol=0,atol=1e-12)
                    for variant in ('frame','both'):
                        test = deepcopy(cfg)
                        if variant=='both':
                            for key in keys:
                                test['geometry'][key] = center['geometry'][key]
                        for dt in (.001,.0005,.00025):
                            r = self.grid[variant,mode,kg,dt]
                            self.assertEqual(r['inputHash'],prior.DIGEST(test))
                            self.assertEqual(r['adjustedHash'],prior.DIGEST(study.reference.translate(test,r['shiftMm'])))
                            self.assertEqual(r['originalHash'],self.old[mode,kg,dt]['inputHash'])
                            self.assertEqual(r['offsetMm'],0.)
        self.assertEqual(len(midpoint),1)

    def test_distinct_simulations(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['plan'],study.PLAN)
        self.assertEqual(len(self.data['rows']),36)
        self.assertEqual(set(self.grid),set(product(['frame','both'],['allocated','reference'],
                                                   [60,90,120],[.001,.0005,.00025])))
        self.assertEqual(sum('reused' not in r for r in self.data['rows']),30)
        for (variant,mode,kg,dt),r in self.grid.items():
            if kg==90 and variant=='both':
                self.assertEqual(r,dict(self.grid['frame',mode,kg,dt],variant='both',reused='frame'))
            else:
                self.assertNotIn('reused',r)
            self.assertEqual(r['checks'],round(4/dt)*5+14)
            self.assertLess(abs(r['after']['errorN']),1e-6)
            self.assertLess(r['maxPowerError'],1e-9)
            self.assertLess(r['peakUse'],.8)
            self.assertEqual(r['continuous'],r['ready'] and r['minPointN']>0 and r['minShare']>=.1)
            self.assertEqual(r['continuous'],r['badChecks']==0 and r['ready'])
            self.assertEqual(r['continuous'],self.grid[variant,mode,kg,.00025]['continuous'])
            self.assertAlmostEqual(sum(r['startN']),r['after']['lineN'],delta=1e-6)
            self.assertEqual(r['after']['loadsN'],r['startN'])
            self.assertGreaterEqual(r['peakStateRowN']+1e-5,max(max(a,b) for _,a,b in r['samples']))
            self.assertTrue(r['continuous'])
            self.assertTrue(r['startGood'] and r['lateHold'])
            self.assertEqual(r['lossTicks'],[])
            if variant=='both':
                self.assertGreater(r['minShare'],.244)
                self.assertGreater(r['minPointN'],9.66)
                self.assertTrue(10.62<r['shiftMm']<13.60)
                fine = self.grid[variant,mode,kg,.00025]
                self.assertAlmostEqual(r['peakStateRowN'],fine['peakStateRowN'],delta=.001)
