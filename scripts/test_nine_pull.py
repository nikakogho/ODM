"""Regression checks for the virtual depth sweep, flat starts and link conflicts."""
import unittest
import numpy as np
from scripts import nine_brace as brace

n = brace.n


class Pull(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = n.b.read(n.OUTPUT)
        cls.braces = n.b.read(brace.OUTPUT)

    def test_inputs(self):
        self.assertEqual(self.braces['sources'], brace.sources())
        self.assertEqual(self.d['controls'], 54)
        self.assertGreater(self.d['excludedHeavyKg'], 30)
        self.assertIsNone(self.d['loadedMotion'])
        self.assertIsNone(self.braces['fitVerified'])
        self.assertEqual(self.d['summary'], n.summarize(self.d['rows']))

    def test_shift_and_start(self):
        self.assertEqual(self.d['checks'], 9006)
        self.assertLess(max(self.d['largest'].values()), 1e-7)
        for key, expected in [('flat', [9, 5, 9]), ('stack', [8, 4, 9])]:
            data = self.d['summary'][key]
            self.assertEqual([data[k]['paths'] for k in n.NAMES], expected)
            for v in data.values():
                lo, hi = v['commonMm']
                self.assertTrue(0 < lo < self.d['shiftMm'] < hi)
                self.assertGreater(v['minShare'], .30)
        for r in self.d['rows']:
            for v in r['scenarios'].values():
                self.assertEqual(v['heelMm'] > 0, v['path'] is not None)
                self.assertEqual(v['checks'], 204 if v['path'] else 3)
            if r['layout'] == 'flat' and r['kg'] == 60 and r['shape'] == 'short':
                self.assertAlmostEqual(r['otherRearLimitMm'], 19.206, places=3)
                self.assertAlmostEqual(r['scenarios']['centred']['heelMm'], 1.303, places=3)

    def test_slab(self):
        origin, size = np.zeros(3), np.ones(3)*2
        def test(y):
            return brace.segment(np.array([-2,y,0]), np.array([2,y,0]), origin, size)
        self.assertEqual(test(0), dict(fraction=.5, insideMm=1))
        self.assertIsNone(test(1))
        self.assertIsNone(test(2))
        self.assertIsNone(brace.segment(size, size*2, origin, size))

    def test_braces(self):
        self.assertEqual(len(self.braces['rows']), 54)
        for r in self.braces['rows']:
            for contacts in (r['start'], r['end']):
                ids = {(v['side'], v['box']) for v in contacts}
                self.assertTrue(({(0,2),(1,3)} if r['layout']=='flat' else {(0,0),(1,1)}) <= ids)
                self.assertGreater(max(v['insideMm'] for v in contacts), 7)
                self.assertTrue(all(0 < v['fraction'] < 1 for v in contacts))
