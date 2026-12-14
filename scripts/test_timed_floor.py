"""Synthetic impact checks and invariants for the unoccupied timed replay."""
import unittest

import numpy as np

from scripts import timed_transfer as study

floor = study.floor


class Step(unittest.TestCase):
    def test_schedule(self):
        for t,length in ((0,3.),(1,2.99),(1.5,2.99),(2.5,2.98),(3.,2.98)):
            l,rate = floor.schedule(t,3.,2.99,.01)
            self.assertAlmostEqual(l,length)
            self.assertAlmostEqual(rate,0)
        for t in (.43,1.23,2.13):
            def length(x):
                return floor.schedule(x,3.,2.99,.01)
            self.assertAlmostEqual(length(t)[1],(length(t+1e-5)[0]-length(t-1e-5)[0])/2e-5)

    def test_impulse(self):
        class Model:
            sole = [(-1.,-.5),(-1.,.5)]
            flat = 0.
            lower = (0.,0.)
        for gap,vz in ((.1,0.),(0.,0.),(0.,2.),(0.,-2.),(.0005,0.)):
            q = [1.+gap,0.,0.,0.]
            v = np.array([-1.,vz,0.,0.])
            out,load,r,gaps = floor.step_floor(Model(),q,v,np.zeros(4),np.eye(4),.001,.3)
            np.testing.assert_allclose(out,v+.001*load,atol=1e-10)
            self.assertAlmostEqual(out[0],max(-1.,-gap/.001))
            self.assertAlmostEqual(out[2],0.)
            self.assertLessEqual(out@out,v@v+1e-10)
            if vz:
                self.assertEqual(r['mode'],'slide')
                self.assertAlmostEqual(abs(out[1]),1.7)


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_sources_and_sampling(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(sorted(c['kg'] for c in self.data['cases']),[60,90,120])
        for case in self.data['cases']:
            self.assertEqual((case['profile'],case['gearKg'],case['mu']),('middle',30,.3))
            self.assertEqual(tuple(r['dt'] for r in case['runs']),study.STEPS)
            for r in case['runs']:
                self.assertEqual(len(r['trace']),121)
                for i,row in enumerate(r['trace']):
                    self.assertAlmostEqual(row['s'],i*.025)
                self.assertAlmostEqual(r['trace'][0]['loadN'],(case['kg']+30)*9.80665,places=4)
                self.assertAlmostEqual(r['deltaJ']-r['workJ']+r['lossJ']-r['floorWorkJ'],r['finalResidualJ'])

    def test_consistency(self):
        for case in self.data['cases']:
            a,b = case['runs']
            for r in (a,b):
                self.assertLess(r['maxDepthMm'],1e-6)
                self.assertLess(r['maxAccelError'],1e-7)
                self.assertLess(r['maxResidualJ'],.008)
                self.assertLess(r['positiveFloorJ'],3e-7)
                self.assertLess(r['floorWorkJ'],0)
                self.assertGreater(r['lossJ'],0)
                self.assertEqual([e['mode'] for e in r['events']],['stick','stick','slide','free'])
                self.assertGreater(r['trace'][60]['loadN'],100)
                self.assertEqual(r['trace'][60]['mode'],'stick')
                self.assertGreater(r['events'][-1]['s'],1.5)
                self.assertLess(r['events'][-1]['s'],1.7)
                self.assertTrue(all(v['loadN']==0 and v['gapMm']>0 for v in r['trace'][68:]))
                self.assertGreater(r['trace'][-1]['gapMm'],10)
            self.assertLess(b['maxResidualJ'],.51*a['maxResidualJ'])
            self.assertLess(abs(b['events'][-1]['s']-a['events'][-1]['s']),.00026)
            for x,y in zip(a['trace'],b['trace'],strict=True):
                self.assertLess(abs(x['gapMm']-y['gapMm']),.0005)
                self.assertLess(abs(x['loadN']-y['loadN']),.52)
