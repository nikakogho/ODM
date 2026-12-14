"""Regression checks for an uninterrupted unoccupied ascent."""
import unittest

from scripts import climb_range as study

climb,read = study.climb,study.read


class ContinuousClimb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = read(climb.OUTPUT)
        cls.ends = read(study.OUTPUT)
        cls.runs = cls.first['runs']+cls.ends['runs']

    def test_grid_and_inputs(self):
        self.assertEqual(self.first['sources'],climb.sources())
        self.assertEqual(self.ends['sources'],study.sources())
        self.assertEqual(len(self.runs),6)
        self.assertEqual({(r['kg'],r['dt']) for r in self.runs},
                         {(kg,dt) for kg in (60,90,120) for dt in climb.timed.STEPS})
        for r in self.runs:
            self.assertEqual((r['gearKg'],r['profile'],r['mu']),(30,'middle',.3))

    def test_schedule(self):
        start,match = 3.1,3.09
        for i in range(121):
            t = i*.025
            self.assertEqual(climb.schedule(t,start,match),climb.floor.schedule(t,start,match,.01))
        for t in (3.,11.,12.):
            length,speed = climb.schedule(t,start,match)
            self.assertAlmostEqual(length,match-(.01 if t==3 else .5))
            self.assertAlmostEqual(speed,0)
        for t in (3.,4.,7.,10.,11.):
            l,r = (climb.schedule(t+delta,start,match)[0] for delta in (-1e-5,1e-5))
            self.assertAlmostEqual((r-l)/2e-5,climb.schedule(t,start,match)[1])

    def test_transfer_prefix(self):
        short = read(climb.control.study.OUTPUT)['runs']
        for run in self.first['runs']:
            baseline = next(r for r in short if r['dt']==run['dt'] and r['trim'])
            self.assertEqual(run['prefixChecked'],121)
            for i,x in enumerate(baseline['trace']):
                self.assertEqual(x,{k:run['trace'][i][k] for k in x})
            self.assertEqual(run['trace'][120]['packJ'],baseline['packJ'])

    def test_contact(self):
        for r in self.runs:
            self.assertIsNone(r['stop'])
            self.assertEqual(r['end'],12.)
            self.assertEqual(len(r['trace']),481)
            self.assertEqual([e['mode'] for e in r['events']],['stick','slide','free'])
            s = r['stats']
            self.assertGreater(s['minWeakShareFree'],.1)
            self.assertGreater(s['minGapAfter3Mm'],0)
            self.assertGreater(s['minHoldGapMm'],490)
            self.assertLess(s['maxDepthMm'],1e-6)
            self.assertLess(s['maxAccelError'],1e-7)
            for i,x in enumerate(r['trace']):
                self.assertAlmostEqual(x['s'],i*.025)
                if x['mode']=='free':
                    self.assertEqual(x['loadN'],0)
                    self.assertGreater(x['weakN'],0)
                    self.assertGreaterEqual(x['gapMm'],-1e-6)
            self.assertAlmostEqual(r['trace'][0]['pullN'],40.,places=5)
            self.assertEqual(r['trace'][0]['riseMm'],0)
            self.assertLess(abs(r['trace'][-1]['riseMm']-500),10)

    def test_ledgers(self):
        for r in self.runs:
            self.assertAlmostEqual(r['packJ'],r['dcJ']+r['packLossJ'])
            self.assertAlmostEqual(r['dcJ'],r['driveLossJ']+r['rotorJ']+r['differentialWorkJ'])
            self.assertAlmostEqual(r['tailJ'],2*40*r['trace'][-1]['actualMm']/1000)
            self.assertAlmostEqual(r['residualJ'],r['deltaJ']-r['workJ']+r['lossJ']-r['floorWorkJ'])
            self.assertLess(r['stats']['maxDriveErrorJ'],1e-7)
            self.assertLess(r['stats']['maxResidualJ'],.005)
        for kg in (60,90,120):
            a,b = sorted((r for r in self.runs if r['kg']==kg),key=lambda r:-r['dt'])
            self.assertLess(b['stats']['maxResidualJ'],a['stats']['maxResidualJ'])
            self.assertLess(abs(a['trace'][-1]['riseMm']-b['trace'][-1]['riseMm']),.01)
