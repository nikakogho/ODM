"""Check archived ascent starts, trajectory evidence and agreement between steps."""
from itertools import product
import unittest

import numpy as np

from scripts import fixed_ascent_report as report

run = report.run


class Climbs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = report.READ(run.OUTPUT)
        cls.pairs = {(p['mode'],p['kg']):p for p in cls.data['pairs']}
        cls.starts = {(r['mode'],r['kg']):r for r in report.READ(run.fixed.OUTPUT)['rows']
                      if r['dt']==.001 and r['variant']=='both'}

    def test_coverage_and_identity(self):
        self.assertEqual(self.data['sources'],report.sources())
        self.assertEqual(self.data['plan'],run.PLAN)
        self.assertEqual(len(self.data['pairs']),6)
        self.assertEqual(set(self.pairs),set(product(['reference','allocated'],[60,90,120])))
        for key,p in self.pairs.items():
            start = self.starts[key]
            self.assertTrue(start['continuous'])
            self.assertEqual([r['dt'] for r in p['runs']],[.0005,.00025])
            for r in p['runs']:
                self.assertEqual(key,(r['mode'],r['kg']))
                self.assertEqual(r['adjustedHash'],start['adjustedHash'])
                self.assertEqual(r['preparedHash'],start['endHash'])
                loads = r['contact']['startN']
                np.testing.assert_allclose([sum(loads[:2]),sum(loads[2:])],start['samples'][-1][1:],
                                           rtol=0,atol=5.01e-6)
                self.assertEqual(r['contact']['calls'],5*r['ticks']+3)
                self.assertEqual(r['sent'],2*r['ticks'])
                self.assertGreater(r['shared'],0)
                self.assertEqual(r['endS'],r['ticks']*r['dt'])
                self.assertLessEqual(r['endS'],14.)
                self.assertTrue(r['checks']['handoff'])
                self.assertEqual(r['passed'],all(r['checks'].values()))
            self.assertEqual(p['runs'][0]['startHash'],p['runs'][1]['startHash'])

    def test_independent_contact_and_numerics(self):
        for p in self.pairs.values():
            for r in p['runs']:
                a = r['contact']
                self.assertGreater(a['minPointN'],0.)
                self.assertGreaterEqual(a['minShare'],.1)
                self.assertLess(a['peakUse'],.8)
                self.assertLess(a['maxPowerError'],1e-9)
                self.assertLessEqual(a['peakSpanError'],1e-12)
                self.assertIsNone(a['firstBad'])
                for k,v in run.pc.prior.LIMITS.items():
                    self.assertTrue(0<=r['energy'][k]<=v)
                self.assertGreaterEqual(r['sampled']['count'],int(r['endS']/.02)+1)
                self.assertLess(r['sampled']['forceN'],1e-6)
                self.assertLess(r['sampled']['positionM'],1e-8)
                self.assertLess(r['sampled']['depthM'],1e-8)
                self.assertEqual(r['checks']['rise_error'],abs(r['riseM']-.5)<=.010)
                self.assertEqual(r['checks']['overshoot'],r['peakRiseM']<=.575)

    def test_pair_agreement(self):
        for key,p in self.pairs.items():
            a,b = p['runs']
            pair = p['comparison']
            self.assertEqual(pair['rise_difference_m'],abs(a['riseM']-b['riseM']))
            self.assertEqual(pair['peak_difference_n'],abs(a['peakN']-b['peakN']))
            self.assertLessEqual(pair['rise_difference_m'],.002)
            self.assertLessEqual(pair['peak_difference_n'],2.)
            self.assertTrue(pair['agreement'])
            self.assertEqual(p['passed'],a['passed'] and b['passed'] and pair['agreement'])
            self.assertEqual(p['previous'] is None,key[1]==90)
            t,h = np.array(p['trace']).T
            self.assertEqual(t[0],0)
            self.assertTrue(np.all((np.diff(t)>0)&(np.diff(t)<=100)))
            self.assertEqual(t[-1],round(b['endS']*1000))
            self.assertAlmostEqual(h[-1],1000*b['riseM'],delta=.001)
            self.assertLessEqual(max(h),1000*b['peakRiseM']+.001)
            timing = p['timing']
            self.assertLess(timing['settleS'],timing['sampledPeakS'])
            self.assertLess(timing['settleM'],.5)
            self.assertGreater(timing['settleMps'],0)
            self.assertLessEqual(timing['sampledPeakM'],b['peakRiseM']+1e-10)
            self.assertGreaterEqual(timing['sampledPeakM']*1000+.001,max(h))
