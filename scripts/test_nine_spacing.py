"""Protect the line controls and separate support and wall intersections."""
import unittest
from scripts import nine_reach as reach

s, b = reach.s, reach.b


class Spacing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = b.read(s.OUTPUT)
        cls.motion = b.read(reach.OUTPUT)

    def test_controls(self):
        r = self.data
        self.assertEqual(self.motion['sources'], reach.sources())
        self.assertEqual(r['checks'], 18*201)
        self.assertEqual(r['summary'], s.summary(r['rows'], r['diameterMm']/2))
        self.assertEqual(r['diameterMm'], 11)
        self.assertAlmostEqual(r['trials'][0]['screens'][-1]['baseline']['zero']['gapMm'],
                               .5893744, places=6)
        for row in r['trials'][0]['screens']:
            hits = row['baseline']['positive']
            self.assertEqual([hits['affected'],hits['first'],hits['last']], [199,1,199])
        self.assertIsNone(r['loadedMotion'])

    def test_supports(self):
        before, after = [self.data['summary'][key] for key in ('0','10')]
        self.assertEqual((before['clear'],after['clear']), (8,9))
        self.assertEqual(before['isolated'], ['elbows-high'])
        self.assertEqual(after['isolated'], [])
        self.assertAlmostEqual(after['minSurfaceMm'], 3.999, places=3)
        for data in (before,after):
            self.assertEqual(data['away'], ['left-forward'])
            self.assertTrue(data['originalSupportsClear'])
            self.assertFalse(data['boxesHit'])
        for row in self.data['rows']:
            self.assertLess(max(row['linear'],row['angular']),1e-7)
            v = row['balance']
            self.assertAlmostEqual(v['roomKg']+v['frameKg'],3.69)
            if row['shiftMm']:
                self.assertGreater(row['lengthMm'],row['previousLengthMm'])
                self.assertGreater(v['frameKg'], s.d.FRAME)
                self.assertGreater(v['heelMm'],0)

    def test_motion_scope(self):
        self.assertIsNone(self.motion['loadedMotion'])
        for row in self.motion['rows']:
            self.assertEqual([v['size'] for v in row['result']], [3224,3224,504,4182])
            for j in (0,1):
                self.assertEqual(row['result'][0]['stats'][j]['lowAway'],
                                 row['result'][1]['stats'][j]['lowAway'])
            second = row['result'][-1]
            if row['shape']=='tall' and row['mesh']==64:
                self.assertEqual((second['common'], second['fixed'], second['added']), (3077,135,0))
                self.assertEqual(second['stats'][1]['lineAway'],44)
                self.assertEqual(second['stats'][1]['bothLowAway'],445)
            for v in row['result']:
                for stats in v['stats']:
                    self.assertLessEqual(stats['lineAway'],stats['line'])
                    self.assertLessEqual(stats['lowAway']+stats['wall'],v['size'])
                    self.assertLessEqual(stats['bothHighAway'],stats['highAway'])
                    self.assertLessEqual(stats['bothLowAway'],stats['lowAway'])
