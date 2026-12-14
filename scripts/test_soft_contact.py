"""Static controls and cross-step verification for the virtual contact comparison."""
from dataclasses import make_dataclass
from itertools import product
from math import cos,sin
import unittest

import numpy as np

from scripts import soft_contact as study


class MatchedForces(unittest.TestCase):
    def test_pitched_body_with_damping(self):
        args = dict(wall_plane_z_m=1.,wall_stiffness_n_per_m=30000.,
                    wall_damping_n_s_per_m=2000.,wall_capacity_n=500.,
                    wall_half_width_m=.5,wall_half_height_m=1.)
        s = make_dataclass('Scene',args.keys())(**args)
        kin = dict(pl=(0.,0.,0.),com=(0.,.1,0.),ql=(cos(.2),sin(.2),0.,0.),
                   vl=(0.,0.,.003),wl=(.01,0.,0.))
        tips = [(0.,y*cos(.4)+z*sin(.4),z*cos(.4)-y*sin(.4)) for y,z in [(-.2,1.004),(.3,1.0015)]]
        soft,moved,match = study.match(s,kin,tips,.5)
        np.testing.assert_allclose(match['depthMm'],[8.,3.])
        np.testing.assert_allclose(match['loadsN'],[30.5,30.5,14.25,14.25])
        displaced = dict(kin,pl=(0.,0.,-.002))
        _,raw,_ = study.wide.split(soft,displaced,tips)
        _,new,_ = study.wide.split(soft,displaced,moved)
        self.assertEqual(raw[2:],[0.,0.])
        np.testing.assert_allclose(new,[23.,23.,6.75,6.75])


class Results(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = study.READ(study.prior.OUTPUT)
        cls.data = study.READ(study.OUTPUT)
        cls.grid = {(r['mode'],r['kg'],r['dt'],r['mm']):r for r in cls.data['rows']}

    def test_starts(self):
        self.assertEqual(self.data['plan'],study.PLAN)
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(len(self.data['starts']),4)
        for r in self.data['starts']:
            old, = [s for s in self.old['starts'] if (s['kg'],s['mode'])==(r['kg'],r['mode'])]
            self.assertEqual(r['startHash'],old['startHash'])
            np.testing.assert_allclose(r['offsetMm'],old['depthMm'],rtol=0,atol=1e-9)
            np.testing.assert_allclose(r['depthMm'],2*np.array(old['depthMm']),rtol=0,atol=1e-9)
            np.testing.assert_allclose(r['loadsN'],old['initialLoadsN'],rtol=0,atol=1e-8)
            self.assertLess(r['wrenchError'],1e-7)
            self.assertEqual((r['stiffness'],r['damping']),(15000.,2000.))

    def test_grid(self):
        self.assertEqual(len(self.data['rows']),24)
        self.assertEqual(set(self.grid),set(product(['reference','allocated'],[60,120],[.001,.0005],[-2,0,2])))
        for key,r in self.grid.items():
            mode,kg,dt,mm = key
            control, = [o for o in self.old['rows'] if (o['mode'],o['kg'],o['dt'],o['mm'])==key]
            self.assertEqual(r['originalPassed'],control['passed'])
            start = self.grid[mode,kg,dt,0]
            np.testing.assert_allclose(r['startN'],np.array(start['startN'])+3.75*mm,rtol=0,atol=1e-8)
            self.assertEqual(r['calls'],5*round(4/dt)+14)
            self.assertTrue(all(r['gates'].values()) and r['ready'] and r['passed'])
            self.assertIsNone(r['first'])
            self.assertGreater(r['minPointN'],0)
            self.assertGreaterEqual(r['minShare'],.1)
            self.assertLess(r['peakUse'],.8)
            self.assertLess(r['maxPowerError'],1e-9)
            self.assertGreaterEqual(r['maxDepthMm']+1e-7,max(r['startN'])/3.75)
            twin = self.grid[mode,kg,.0005,mm]
            for field,eps in [('minPointN',.00013),('minShare',4e-6),('maxDepthMm',7e-6)]:
                self.assertAlmostEqual(r[field],twin[field],delta=eps)

    def test_upper_share_counterexample_at_start_only(self):
        r = self.grid['allocated',60,.0005,0]
        loads = np.array(r['startN'])-3.75*2.2
        self.assertGreater(min(loads),0)
        self.assertAlmostEqual(sum(loads[2:])/sum(loads),.09942,places=5)
