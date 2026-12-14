"""Verify the paired speed comparison from published receipts."""
import unittest

from scripts import slower_report as s


class Slower(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.READ(s.trial.OUTPUT)
        cls.original = s.READ(s.run.OUTPUT)['pairs']
        cls.pairs = cls.data['pairs']

    def test_grid(self):
        self.assertEqual(self.data['sources'],s.sources())
        self.assertEqual((self.data['originalMps'],self.data['requestMps']),(.135,.120))
        self.assertEqual(len(self.pairs),6)
        self.assertEqual(self.data['allImproved'],all(p['improved'] for p in self.pairs))
        self.assertTrue(self.data['allImproved'])
        for p,q in zip(self.pairs,self.original,strict=True):
            self.assertEqual((p['mode'],p['kg']),(q['mode'],q['kg']))
            self.assertEqual([r['dt'] for r in p['runs']],[.0005,.00025])
            self.assertEqual(p['runs'][0]['startHash'],p['runs'][1]['startHash'])
            for a,b,d in zip(q['runs'],p['runs'],p['changes'],strict=True):
                for key in ('mode','kg','dt','startHash','preparedHash','adjustedHash'):
                    self.assertEqual(a[key],b[key])
                self.assertEqual(a['contact']['startN'],b['contact']['startN'])
                self.assertNotEqual(a['framesHash'],b['framesHash'])
                self.assertEqual(d['dt'],a['dt'])
                self.assertAlmostEqual(d['peakReductionMm'],1000*(a['peakRiseM']-b['peakRiseM']))
                self.assertAlmostEqual(d['extraS'],b['endS']-a['endS'])
                self.assertAlmostEqual(d['finalShiftMm'],1000*(b['riseM']-a['riseM']))
                self.assertGreater(d['peakReductionMm'],0.)
                for trial,r,speed in ((d['original'],a,.135),(d['slower'],b,.12)):
                    self.assertAlmostEqual(trial['requestMps'],speed)
                    self.assertAlmostEqual(trial['observedMps'],speed,delta=.002)
                    self.assertAlmostEqual(trial['peakM'],r['peakRiseM'],delta=.0001)
                self.assertLess(d['slower']['peakM'],d['original']['peakM'])

    def test_gates(self):
        for p in self.pairs:
            a,b = p['runs']
            self.assertTrue(p['passed'] and p['comparison']['agreement'])
            self.assertLessEqual(abs(a['riseM']-b['riseM']),.002)
            self.assertLessEqual(abs(a['peakN']-b['peakN']),2.)
            for r in p['runs']:
                self.assertTrue(r['passed'] and all(r['checks'].values()) and r['brakes'])
                self.assertEqual(r['terminal'],'I2_2C_SHORT_SUPPORTED_ASCENT_COMPLETE')
                self.assertEqual(r['fault'],'NONE')
                self.assertLessEqual(r['endS'],14)
                self.assertEqual(r['endS'],r['dt']*r['ticks'])
                self.assertLessEqual(abs(.5-r['riseM']),.01)
                self.assertLessEqual(r['peakRiseM'],.575)
                self.assertEqual(r['contact']['calls'],5*r['ticks']+3)
                self.assertEqual(r['sent'],2*r['ticks'])
                self.assertGreater(r['contact']['minPointN'],0.)
                self.assertGreaterEqual(r['contact']['minShare'],.1)
                self.assertLess(r['sampled']['forceN'],1e-6)
                self.assertLess(r['sampled']['positionM'],1e-8)
                self.assertLess(r['sampled']['depthM'],1e-8)
            self.assertEqual(p['trace'][0],[0,0])
            self.assertEqual(p['trace'][-1][0],round(1000*b['endS']))
            self.assertAlmostEqual(p['trace'][-1][1],1000*b['riseM'],delta=.001)
            self.assertLess(p['timing']['settleS'],p['timing']['sampledPeakS'])
