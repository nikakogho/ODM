"""Public checks for the four-point settling comparison."""
from itertools import product
import unittest

import numpy as np

from scripts import start_shift as study


class ShiftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.READ(study.OUTPUT)
        cls.starts = {(r['mode'],r['kg']):r for r in cls.data['starts']}
        cls.grid = {(r['mode'],r['kg'],r['dt'],r['mm']):r for r in cls.data['rows']}

    def test_translation_and_row_share(self):
        original = tuple(range(26))
        expected = list(original)
        expected[2] += .004
        expected[15] += .004
        self.assertEqual(study.translate(original,4),tuple(expected))
        self.assertEqual(study.share([1,1,3,15]),.1)
        self.assertEqual(study.share([8,7,0,5]),.25)
        self.assertEqual(study.share([0]*4),0)

    def test_sources_and_grid(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['plan'],study.PLAN)
        self.assertEqual(len(self.data['starts']),6)
        self.assertEqual(len(self.data['rows']),108)
        modes = ['reference','proportional','allocated']
        self.assertEqual(set(self.grid),set(product(modes,[60,120],[.001,.0005],[-4,-2,-1,-.5,0,.5,1,2,4])))
        light = study.READ(study.gear.OUTPUT)
        for (mode,kg),info in self.starts.items():
            prior = study.READ(study.gear.prior.OUTPUT) if mode=='reference' else light[mode]
            ref,other = [s for s in prior['starts'] if s['kg']==kg]
            for k in ('startHash','inputHash'):
                self.assertEqual(info[k],ref[k])
                self.assertEqual(info[k],other[k])
            self.assertEqual(info['gearKg'],30 if mode=='reference' else 25)
            np.testing.assert_allclose(info['initialLoadsN'],ref['points']['minimumN'],rtol=0,atol=1e-8)

    def test_initial_forces(self):
        for (mode,kg,dt,mm),r in self.grid.items():
            info = self.starts[mode,kg]
            self.assertEqual(info['stiffness'],30000)
            force = [max(0,f+7.5*mm) if depth+mm>0 else 0.
                     for depth,f in zip(np.repeat(info['depthMm'],2),info['initialLoadsN'],strict=True)]
            np.testing.assert_allclose(r['startN'],force,rtol=0,atol=1e-8)
            fraction = min(sum(force[:2]),sum(force[2:]))/sum(force) if sum(force) else 0.
            self.assertAlmostEqual(r['startShare'],fraction)
            if min(force)==0 or fraction<.1:
                self.assertEqual(r['firstState']['tick'],0)
                self.assertEqual(r['firstState']['reason'],'separation' if min(force)==0 else 'share')

    def test_stop_and_audit(self):
        for (mode,kg,dt,mm),r in self.grid.items():
            self.assertLess(r['peakUse'],.8)
            self.assertLess(r['maxPowerError'],1e-9)
            self.assertEqual(r['passed'],r['minShare']>=.1 and r['minPointN']>0 and bool(r['ready']))
            self.assertEqual(r['passed'],self.grid[mode,kg,.0005,mm]['passed'])
            if mm==0:
                self.assertTrue(r['passed'])
            if r['firstState']:
                event = r['firstState']
                self.assertEqual(event['stage'],0)
                self.assertLessEqual(5*r['first']['tick']+r['first']['stage'],5*event['tick'])
                self.assertEqual(r['calls'],5*event['tick']+1)
                self.assertIsNone(r['ready'])
                self.assertFalse(r['passed'])
            else:
                self.assertEqual(r['calls'],round(4/dt)*5+14)
                self.assertIsNotNone(r['gates'])
                self.assertEqual(r['passed'],r['ready'] and r['first'] is None)

    def test_common_outcomes(self):
        for (mode,kg,dt,mm),r in self.grid.items():
            if (kg==60 and mm<=-2) or (kg==120 and mm==-4 and mode!='reference'):
                self.assertEqual(r['firstState']['reason'],'separation')
                self.assertEqual(r['firstState']['tick'],0)
                self.assertEqual(r['startN'][2:],[0,0])
            elif kg==60 and mm==4:
                self.assertGreater(r['startShare'],.1)
                self.assertGreater(r['minPointN'],0)
                self.assertEqual(r['firstState']['reason'],'share')
                self.assertTrue(.059<=r['firstState']['tick']*dt<=.0701)
            else:
                self.assertTrue(r['passed'])
                self.assertTrue(all(r['gates'].values()))
