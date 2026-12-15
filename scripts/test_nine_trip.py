"""A supported return and a landing are separate questions."""
import unittest

from scripts import nine_trip as t


class Trip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = t.b.read(t.OUTPUT)
        cls.pairs = cls.data['pairs']
        cls.ascent = t.b.read(t.n.OUTPUT)['pairs']

    def test_inputs(self):
        self.assertEqual(self.data['sources'],t.sources())
        self.assertEqual(len(self.pairs),4)
        self.assertEqual(len({r['framesHash'] for p in self.pairs for r in p['runs']}),8)
        self.assertEqual(len({r['point']['historyHash'] for p in self.pairs for r in p['runs']}),8)
        for k in ('groundReaction','fullRange','armClearance'):
            self.assertIsNone(self.data[k])
        self.assertTrue(self.data['passed'])

    def test_continuous_motion(self):
        for p,old in zip(self.pairs,self.ascent,strict=True):
            for k in ('branch','kg','shape'):
                self.assertEqual(p[k],old[k])
            for r,a in zip(p['runs'],old['runs'],strict=True):
                self.assertEqual(r['ascentHash'],a['framesHash'])
                self.assertEqual(r['inputHash'],a['adjustedHash'])
                self.assertEqual(r['topS'],a['endS'])
                self.assertEqual(r['topMm'],1000*a['riseM'])
                self.assertLess(r['topS'],r['returnS'])
                self.assertAlmostEqual(r['targetS']-r['returnS'],6.25,delta=.005001)
                self.assertGreaterEqual(r['endS']-r['targetS'],.995)
                self.assertLessEqual(r['endS']-r['topS'],14)
                self.assertFalse(r['legacyTopGoal'])
                self.assertTrue(all(r['checks'].values()))
                self.assertTrue(r['passed'])
                self.assertLess(abs(r['endMm']),6)
                self.assertLess(r['minimumMm'],r['endMm'])
                point = r['point']
                self.assertEqual(point['count'],5*r['ticks']+3)
                self.assertEqual(len(point['minimumN']),4)
                self.assertGreater(min(point['minimumN']),0)
                self.assertGreaterEqual(point['minShare'],.1)
                self.assertEqual(point['sampled']['count'],r['foot']['samples'])
                self.assertLess(point['sampled']['forceN'],1e-6)

    def test_same_floor(self):
        for p in self.pairs:
            first,last = p['runs']
            self.assertEqual([first['dt'],last['dt']],[.0005,.00025])
            self.assertEqual(first['inputHash'],last['inputHash'])
            self.assertTrue(p['passed'] and p['comparison']['agreement'])
            self.assertAlmostEqual(p['comparison']['rise_difference_m']*1000,abs(first['endMm']-last['endMm']))
            self.assertAlmostEqual(p['comparison']['peak_difference_n'],abs(first['peakN']-last['peakN']))
            for r in p['runs']:
                foot = r['foot']
                self.assertAlmostEqual(foot['startMm'],0,places=5)
                self.assertGreater(foot['beforeMm'],-1e-5)
                self.assertLess(foot['meshDifferenceMm'],1e-6)
                self.assertLess(foot['minimumMm'],-5)
                self.assertLess(foot['endMm'],0)
                self.assertGreater(foot['stepMinimumMm'],16)
                a,b = foot['firstCrossS']
                self.assertLessEqual(b-a,.020001)
                self.assertTrue(r['returnS']<a<b<foot['minimumS']<r['endS'])
            inset = last['foot']['inset']
            self.assertEqual(inset[-1][0],round(1000*last['endS']))
            self.assertEqual(last['plot'][-1],[inset[-1][0],0,round(last['endMm'],3)])
            for i,k in enumerate(('minimumMm','stepMinimumMm'),1):
                self.assertEqual(min(s[i] for s in inset),round(last['foot'][k],3))
