"""Match the 30 kg ascents to the new preparation and original slower comparison."""
import unittest

from scripts import lower_ascent as study


class LowerAscent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.READ(study.OUTPUT)
        cls.ready = {r['kg']:r for r in study.READ(study.hold.OUTPUT)['rows'] if r['dt']==.001}
        cls.old = {p['kg']:p for p in study.READ(study.slow.trial.OUTPUT)['pairs'] if p['mode']=='reference'}

    def test_starts(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['requestMps'],.12)
        self.assertCountEqual([p['kg'] for p in self.data['pairs']],[60,90,120])
        for p in self.data['pairs']:
            kg = p['kg']
            start = self.ready[kg]
            self.assertEqual(p['mode'],'lower')
            self.assertEqual([r['dt'] for r in p['runs']],[.0005,.00025])
            self.assertEqual(p['runs'][0]['startHash'],p['runs'][1]['startHash'])
            for a,r in zip(self.old[kg]['runs'],p['runs'],strict=True):
                self.assertEqual(r['dt'],a['dt'])
                self.assertNotEqual(r['startHash'],a['startHash'])
                self.assertEqual(r['preparedHash'],start['endHash'])
                self.assertEqual(r['adjustedHash'],start['adjustedHash'])
                self.assertAlmostEqual(sum(r['contact']['startN'][:2]),start['samples'][-1][1],delta=5.01e-6)
                self.assertAlmostEqual(sum(r['contact']['startN'][2:]),start['samples'][-1][2],delta=5.01e-6)
                self.assertEqual(r['speed']['requestMps'],.12)
                self.assertAlmostEqual(r['speed']['peakM'],r['peakRiseM'],delta=.0001)
                self.assertEqual(r['contact']['calls'],5*r['ticks']+3)
                self.assertEqual(r['sent'],2*r['ticks'])

    def test_agreement(self):
        self.assertTrue(self.data['passed'])
        for p in self.data['pairs']:
            a,b = p['runs']
            self.assertTrue(p['passed'] and p['comparison']['agreement'])
            self.assertLessEqual(abs(a['riseM']-b['riseM']),.002)
            self.assertLessEqual(abs(a['peakN']-b['peakN']),2.)
            for r in p['runs']:
                self.assertEqual(r['terminal'],'I2_2C_SHORT_SUPPORTED_ASCENT_COMPLETE')
                self.assertTrue(r['passed'] and all(r['checks'].values()) and r['brakes'])
                self.assertEqual(r['fault'],'NONE')
                self.assertLessEqual(r['endS'],14.)
                self.assertLessEqual(abs(r['riseM']-.5),.01)
                self.assertLessEqual(r['peakRiseM'],.575)
                self.assertGreater(r['contact']['minPointN'],0.)
                self.assertGreaterEqual(r['contact']['minShare'],.1)
                self.assertLess(r['sampled']['forceN'],1e-6)
                self.assertLess(r['sampled']['positionM'],1e-8)
                self.assertLess(r['sampled']['depthM'],1e-8)
            self.assertAlmostEqual(p['trace'][-1][1],b['riseM']*1000,delta=.001)
