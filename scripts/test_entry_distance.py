"""Verify initial force balance and the full contact record without private inputs."""
from itertools import product
import unittest

import numpy as np

from scripts import entry_distance as study


class PredictedDistance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.READ(study.OUTPUT)
        cls.grid = cls.index(cls.data)
        cls.controls = cls.index(study.READ(study.entry.OUTPUT))

    @staticmethod
    def index(data):
        return {(r['mode'],r['kg'],r['dt']):r for r in data['rows']}

    def test_prediction_rule(self):
        cfg = dict(geometry=dict(initial_com_world_m=[2.,3.,4.]),person=dict(mass_kg=90.))
        trial = study.translate(cfg,12.)
        self.assertEqual(trial['geometry']['initial_com_world_m'],[2.,3.,4.012])
        self.assertEqual(cfg['geometry']['initial_com_world_m'],[2.,3.,4.])
        self.assertAlmostEqual(study.balance(lambda x:max(0.,x+3.)+max(0.,x-2.)-7.),3.)
        with self.assertRaises(ValueError):
            study.balance(lambda x:x+30)

    def test_frozen_controls(self):
        self.assertEqual(self.data['plan'],study.PLAN)
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(len(self.data['rows']),18)
        self.assertEqual(set(self.grid),set(product(['reference','allocated'],[60,90,120],[.001,.0005,.00025])))
        for key,r in self.grid.items():
            mode,kg,dt = key
            old = self.controls[key]
            for name in ('inputHash','offsetMm','calls'):
                self.assertEqual(r[name],old[name])
            self.assertNotEqual(r['inputHash'],r['adjustedHash'])
            fine = self.grid[mode,kg,.00025]
            for name in ('before','after','shiftMm','adjustedHash'):
                self.assertEqual(r[name],fine[name])
            self.assertEqual(r['before']['loadsN'],old['startN'])
            self.assertEqual(r['after']['loadsN'],r['startN'])
            self.assertAlmostEqual(r['after']['wallN'],r['after']['lineN'],delta=1e-6)
            self.assertLess(abs(r['after']['errorN']),1e-6)
            self.assertGreater(abs(r['before']['errorN']),1.)
            self.assertGreater(r['shiftMm'],0.)
            self.assertTrue(all(new<before for new,before in zip(r['after']['paidM'],r['before']['paidM'])))
            np.testing.assert_allclose(r['depthMm'],np.array(old['depthMm'])+r['shiftMm'],rtol=0,atol=1e-8)
            loads = np.repeat(np.maximum(0,r['depthMm'])*3.75,2)
            np.testing.assert_allclose(r['startN'],loads,rtol=0,atol=1e-8)
            self.assertAlmostEqual(sum(loads),r['after']['lineN'],delta=1e-6)

    def test_contact(self):
        for key,r in self.grid.items():
            self.assertEqual(r['calls'],5*round(4/r['dt'])+14)
            self.assertEqual(r['checks'],r['calls'])
            self.assertEqual(r['ready'],all(r['gates'].values()))
            self.assertLess(r['maxPowerError'],1e-9)
            self.assertLess(r['peakUse'],.8)
            self.assertEqual(r['continuous'],r['minShare']>=.1 and r['minPointN']>0 and r['ready'])
            self.assertEqual(r['continuous'],r['badChecks']==0 and r['ready'])
            self.assertGreaterEqual(r['peakRowN'],r['peakStateRowN'])
            self.assertGreaterEqual(r['peakStateRowN']+1e-5,max(max(a,b) for _,a,b in r['samples']))
            self.assertEqual(r['samples'][0][0],0.)
            self.assertEqual(r['samples'][-1][0],4000.)
            self.assertTrue(r['continuous'])
            self.assertFalse(r['lossTicks'])
            self.assertGreater(r['minShare'],.239)
            self.assertGreater(r['minPointN'],9.19)
            self.assertEqual(r['peakStateRowN']>self.controls[key]['peakStateRowN'],key[:2]==('reference',120))
            self.assertAlmostEqual(r['peakStateRowN'],self.grid[(*key[:2],.00025)]['peakStateRowN'],delta=.0012)
