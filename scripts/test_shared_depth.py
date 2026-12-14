"""Verify paired fixed and single-adjustment runs against public evidence."""
from itertools import product
import unittest

import numpy as np

from scripts import shared_depth as experiment


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.starts = experiment.READ(experiment.study.OUTPUT)['starts']
        cls.results = experiment.READ(experiment.OUTPUT)
        cls.grid = {(r['mode'],r['kg'],r['variant'],r['dt'],r['mm']):r for r in cls.results['rows']}

    def test_single_axis(self):
        expected = np.array([s['tips'] for s in self.starts]).mean(axis=0)
        expected[:,0] = 0
        np.testing.assert_allclose(expected,self.results['meanTips'],rtol=0,atol=1e-12)
        for s in self.starts:
            params = self.starts,s['mode'],s['kg']
            fixed,dz = experiment.layout(*params,'fixed')
            self.assertEqual(dz,0)
            np.testing.assert_allclose(expected,fixed)
            moved,offset = experiment.layout(*params,'translated')
            np.testing.assert_allclose(np.subtract(moved,fixed),[[0.,0.,offset/1000]]*2,rtol=0,atol=1e-12)
            self.assertAlmostEqual(np.mean(np.array(moved)[:,2]),np.mean(np.array(s['tips'])[:,2]))

    def test_sources_and_grid(self):
        self.assertEqual(self.results['sources'],experiment.sources())
        self.assertEqual(self.results['plan'],experiment.PLAN)
        self.assertEqual(len(self.results['rows']),48)
        self.assertEqual(set(self.grid),set(product(['allocated','reference'],[60,120],
                                                 ['fixed','translated'],[.001,.0005],[-2,0,2])))
        for key,r in self.grid.items():
            mode,kg,variant,dt,mm = key
            _,offset = experiment.layout(self.starts,mode,kg,variant)
            self.assertAlmostEqual(r['offsetMm'],offset)
            twin = self.grid[mode,kg,variant,.0005,mm]
            self.assertEqual(r['passed'],twin['passed'])
            self.assertEqual(r['passed'],bool(r['ready']) and r['first'] is None)
            self.assertLess(r['maxPowerError'],1e-9)
            if r['firstState']:
                self.assertEqual(r['calls'],5*r['firstState']['tick']+1)
                self.assertIsNone(r['ready'])
            else:
                self.assertEqual(r['calls'],round(4/dt)*5+14)
                self.assertEqual(r['ready'],all(r['gates'].values()))
            if r['passed']:
                self.assertGreater(r['minPointN'],0)
                self.assertGreaterEqual(r['minShare'],.1)

    def test_fixed_failures_and_translated_margins(self):
        for (mode,kg,variant,dt,mm),r in self.grid.items():
            if variant=='translated':
                self.assertTrue(r['passed'])
                self.assertGreater(r['minShare'],.211)
                self.assertGreater(r['minPointN'],5.87)
                self.assertLess(r['maxDepthMm'],14.02)
                twin = self.grid[mode,kg,variant,.0005,mm]
                self.assertAlmostEqual(r['minShare'],twin['minShare'],delta=1e-5)
            elif kg==120 and mode=='reference' and mm<=0:
                self.assertEqual(r['firstState']['reason'],'separation')
                self.assertEqual(r['firstState']['tick'],0)
            elif kg==60 and mode=='allocated' and mm>=0:
                self.assertEqual(r['firstState']['reason'],'share')
                self.assertGreater(r['firstState']['tick'],0)
            else:
                self.assertTrue(r['passed'])
