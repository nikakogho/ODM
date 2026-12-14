"""Independent controls for the predicted setting and the fixed comparison."""
from copy import deepcopy
from itertools import product
import unittest

import numpy as np

from scripts import midpoint as study


class Prediction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frame = study.READ(study.source.OUTPUT)
        cls.data = study.READ(study.OUTPUT)

    def test_rule_frozen_before_trial(self):
        for mode,expected in [('reference',2.30489),('allocated',-2.30489)]:
            offset,tips = study.prediction(self.frame,mode,'predicted')
            zero,base = study.prediction(self.frame,mode,'fixed')
            self.assertAlmostEqual(offset,expected,places=5)
            self.assertEqual(zero,0)
            np.testing.assert_array_equal(base,self.frame['meanTips'])
            np.testing.assert_allclose(np.subtract(tips,base),[[0,0,offset/1000]]*2,rtol=0,atol=1e-12)
            altered = deepcopy(self.frame)
            for r in altered['rows']:
                if r['mode']==mode and r['variant']=='translated':
                    r['offsetMm'] += 1
                    break
            with self.assertRaises(ValueError):
                study.prediction(altered,mode,'predicted')

    def test_inputs(self):
        a = dict(name='a',person=dict(mass_kg=60.,lower_fraction=.55),equipment=dict(mass_kg=30.),
                 geometry=dict(left_eye_lower_local_m=[0.,2.,4.],right_eye_lower_local_m=[2.,3.,5.]))
        b = dict(name='b',person=dict(mass_kg=120.,lower_fraction=.55),equipment=dict(mass_kg=30.),
                 geometry=dict(left_eye_lower_local_m=[-2.,4.,6.],right_eye_lower_local_m=[4.,5.,7.]))
        got = study.midpoint(a,b)
        self.assertEqual(got['geometry'],dict(left_eye_lower_local_m=[-1.,3.,5.],right_eye_lower_local_m=[3.,4.,6.]))
        self.assertEqual(got['person']['mass_kg'],90)
        self.assertEqual(a['person']['mass_kg'],60)
        b['equipment']['mass_kg'] = 25
        with self.assertRaises(ValueError):
            study.midpoint(a,b)

    def test_comparison(self):
        self.assertEqual(self.data['plan'],study.PLAN)
        self.assertEqual(self.data['sources'],study.sources())
        for mode,kg in [('reference',30),('allocated',25)]:
            s = self.data['starts'][mode]
            self.assertTrue(s['ready'] and all(s['gates'].values()))
            self.assertEqual((s['kg'],s['gearKg']),(90,kg))
        grid = {(r['mode'],r['variant'],r['dt'],r['mm']):r for r in self.data['rows']}
        self.assertEqual(len(self.data['rows']),24)
        self.assertEqual(set(grid),set(product(['reference','allocated'],['predicted','fixed'],[.001,.0005],[0,-2,2])))
        for (mode,variant,dt,mm),r in grid.items():
            self.assertEqual(r['kg'],90)
            self.assertEqual(r['offsetMm'],study.prediction(self.frame,mode,variant)[0])
            self.assertLess(r['maxPowerError'],1e-9)
            self.assertEqual(r['passed'],grid[mode,variant,.0005,mm]['passed'])
            self.assertEqual(r['passed'],r['minShare']>=.1 and r['minPointN']>0 and r['peakUse']<1 and bool(r['ready']))
            self.assertEqual(r['calls'],5*round(4/dt)+14)
            self.assertTrue(r['passed'] and all(r['gates'].values()))
            self.assertGreater(r['minShare'],.20)
            self.assertLess(r['peakUse'],.8)
            ref = grid[mode,variant,dt,0]
            np.testing.assert_allclose(r['startN'],np.array(ref['startN'])+mm*3.75,rtol=0,atol=1e-8)
