"""Four point force law and persisted virtual comparison."""
from itertools import product
import math
from types import SimpleNamespace
import unittest

import numpy as np

from scripts import wide_contact as report

wide = report.wide


class Contacts(unittest.TestCase):
    def setUp(self):
        self.s = SimpleNamespace(wall_plane_z_m=1.,wall_stiffness_n_per_m=200.,
                                 wall_damping_n_s_per_m=20.,wall_capacity_n=100.,
                                 wall_half_width_m=.5,wall_half_height_m=1.)
        self.kin = dict(pl=(0.,0.,0.),com=(0.,.1,0.),ql=(1.,0.,0.,0.),vl=(0.,0.,0.),wl=(0.,0.,0.))
        self.tips = ((0.,-.3,1.1),(0.,.3,1.2))

    def test_symmetric(self):
        for speed in (0.,-.2,.2,10.):
            kin = dict(self.kin,vl=(0.,0.,speed))
            original,loads,_ = wide.ORIGINAL(self.s,kin,self.tips)
            modified,split,power = wide.split(self.s,kin,self.tips)
            self.assertLess(power,1e-12)
            np.testing.assert_allclose(split,np.repeat(loads,2)/2)
            self.assertLess(wide.rows.wrench_error(original,modified),1e-12)
            self.assertAlmostEqual(original.utilization,modified.utilization)

    def test_rotation(self):
        # Only the advancing tips receive additional damping force.
        kin = dict(self.kin,wl=(0.,1.,0.))
        wall,forces,error = wide.split(self.s,kin,self.tips)
        np.testing.assert_allclose(forces,[7.,5.,12.,10.])
        self.assertAlmostEqual(wall.moment_about_com_n_m[1],-1.6)
        self.assertAlmostEqual(wall.normal_n,34.)
        self.assertLess(error,1e-12)
        centred,_,_ = wide.split(self.s,kin,self.tips,width=0)
        self.assertAlmostEqual(centred.normal_n,30.)

    def test_loss_hidden_by_row(self):
        probe = wide.Probe()
        kin = dict(self.kin,ql=(math.cos(.15),0.,math.sin(.15),0.))
        _,loads,_ = probe(self.s,kin,self.tips)
        self.assertGreater(min(loads),0)
        self.assertEqual(probe.stats['missingAny'],1)
        self.assertEqual(sum(probe.stats['missing']),1)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = report.READ(report.OUTPUT)

    def test_momentum(self):
        self.assertEqual(self.d['sources'],report.sources())
        self.assertEqual(self.d['plan'],wide.PLAN)
        grid = {(r['gear'],r['kg'],r['sign'],r['dt']):r for r in self.d['previous']}
        self.assertEqual(set(grid),set(product([30,40],[60,120],[-1,0,1],report.base.STEPS)))
        for (gear,kg,sign,dt),r in grid.items():
            self.assertLess(r['maxErrorNms'],.0032)
            if not sign:
                self.assertLess(r['peakChangeNms'],1e-10)
                continue
            mid = r['midpoint']
            self.assertLess(abs(mid['imbalance']-mid['observed']),.008)
            self.assertGreater(sign*mid['imbalance'],.26)
            self.assertLess(sign*r['after']['observed'],0.)
            for stage in ('midpoint','release','after'):
                v = r[stage]
                self.assertAlmostEqual(v['total'],v['wall']+v['mean']+v['imbalance'])
                self.assertAlmostEqual(v['total'],-grid[gear,kg,-sign,dt][stage]['total'],places=7)

    def test_wide_grid(self):
        rows = self.d['rows']
        self.assertEqual(len(rows),12)
        self.assertEqual({(r['kg'],r['sign'],r['dt']) for r in rows},
                         set(product([60,120],[-1,0,1],report.base.STEPS)))
        for row in rows:
            kg,sign = row['kg'],row['sign']
            self.assertTrue(row['passed'] and row['executed'] and row['energyPass'])
            self.assertEqual(row['fault'],'NONE')
            self.assertEqual(row['prefix']['count'],76)
            self.assertLess(row['yaw']['maxErrorNms'],.003)
            probe = row['points']
            self.assertTrue(row['continuous'])
            self.assertEqual(probe['calls'],5*round(row['endS']/row['dt'])+1)
            self.assertEqual(probe['missing'],[0]*4)
            self.assertEqual(probe['missingAny'],0)
            self.assertGreater(min(probe['minimumN']),12.83)
            self.assertLess(probe['maxPowerError'],1e-15)
            self.assertLess(row['settling']['yaw']['lastSecondPeak'],.00065)
            if sign:
                self.assertEqual(row['endS'],{60:11.57,120:10.625}[kg])
                mid = row['yaw']['midpoint']
                self.assertLess(sign*mid['wall'],-.3)
                self.assertGreater(sign*mid['imbalance'],.27)
                self.assertLess(abs(mid['observed']),.071)
            else:
                quiet = row['straight']
                self.assertEqual(quiet['onlyOriginal']+quiet['onlySplit'],0)
                self.assertGreater(quiet['matched'],530)
                self.assertLess(quiet['maxComM'],1e-12)
                self.assertLess(quiet['maxTensionN'],3e-9)
        self.assertEqual(len(self.d['pairs']),6)
        for p in self.d['pairs']:
            self.assertTrue(p['passed'] and p['continuous'] and p['full']['agreement'])
            self.assertLess(p['common']['lineDifferenceN'],.78)


if __name__=='__main__':
    unittest.main()
