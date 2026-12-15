"""Verify the static to moving handoff and both steps of each pilot ascent."""
import unittest
from scripts import nine_rise as study


class Rise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.b.read(study.OUTPUT)
        cls.pairs = cls.data['pairs']

    def test_case_grid(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(len(self.pairs),4)
        self.assertCountEqual([(p['shape'],p['kg'],p['branch']) for p in self.pairs],
                              [(s,k,b) for s,k in study.h.CORNERS for b in study.h.BRANCHES])
        self.assertEqual(len({r['framesHash'] for p in self.pairs for r in p['runs']}),8)
        self.assertEqual(self.data['passed'],all(p['passed'] for p in self.pairs))
        for k in ('armClearance','returnMotion','fullRange'):
            self.assertIsNone(self.data[k])

    def test_contact_history_and_handoff(self):
        for p in self.pairs:
            hold, = [r for r in study.selection() if study.mode(r)==p['mode']]
            for r in p['runs']:
                self.assertEqual(r['preparedHash'],hold['endHash'])
                self.assertEqual(r['adjustedHash'],hold['adjustedHash'])
                self.assertEqual(r['speed']['requestMps'],.12)
                contact = r['contact']
                for expected,actual in zip(hold['initial']['loadsN'],contact['startN'],strict=True):
                    self.assertAlmostEqual(expected,actual,places=6)
                self.assertEqual(contact['calls'],5*r['ticks']+3)
                self.assertEqual(r['checks']['contact'],contact['firstBad'] is None)
                self.assertGreater(r['sampled']['count'],len(p['trace']))
                self.assertLess(r['sampled']['forceN'],1e-6)
                self.assertLess(r['sampled']['positionM'],1e-8)
                self.assertLess(r['sampled']['depthM'],1e-8)
                self.assertEqual(r['passed'],all(r['checks'].values()))

    def test_step_agreement(self):
        for p in self.pairs:
            a,b = p['runs']
            self.assertEqual([a['dt'],b['dt']],[.0005,.00025])
            self.assertEqual(a['startHash'],b['startHash'])
            self.assertEqual(p['trace'][0],[0,0])
            self.assertEqual(p['trace'][-1],[round(1000*b['endS']),round(1000*b['riseM'],3)])
            comparison = p['comparison']
            self.assertEqual(comparison['agreement'],all(comparison['checks'].values()))
            self.assertAlmostEqual(comparison['rise_difference_m'],abs(a['riseM']-b['riseM']))
            self.assertAlmostEqual(comparison['peak_difference_n'],abs(a['peakN']-b['peakN']))
            self.assertEqual(p['passed'],a['passed'] and b['passed'] and comparison['agreement'])
