"""Verify the lower-frame mass translation, clearance screens and failed start."""
import unittest
import numpy as np
from scripts import nine_detour as d


class Detour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = d.b.read(d.OUTPUT)

    def test_saved(self):
        r = self.data
        self.assertEqual(r['sources'], d.sources())
        self.assertEqual(r['summary'], d.summary(r['rows']))
        self.assertEqual(r['controls'], 18)
        self.assertEqual(r['checks'], 26*201+1)
        self.assertLess(max(r['maxError'].values()), 1e-7)
        self.assertIsNone(r['measuredMass'])
        self.assertIsNone(r['loadedMotion'])
        self.assertIsNone(r['fitVerified'])

    def test_frame_and_remaining_room(self):
        for r in self.data['rows']:
            self.assertGreater(r['lengthMm'], r['originalLengthMm'])
            self.assertLess(r['scaled']['roomKg'], r['fixed']['roomKg'])
            for k in ('fixed', 'scaled'):
                self.assertAlmostEqual(r[k]['frameKg']+r[k]['roomKg'], 3.69)
                self.assertGreater(r[k]['heelMm'], 0)
            for name, trial in r['scenarios'].items():
                failed = (r['kg'], r['shape'], name)==(60, 'short', 'rear')
                self.assertEqual(trial['trace'] is None, failed)
                self.assertEqual(trial['observations'], 1 if failed else 201)
                if failed:
                    self.assertAlmostEqual(r['fixed']['limitMm'], 83.628, places=3)
                    self.assertLess(trial['heelMm'], 0)
                self.assertEqual([g['mesh'] for g in trial['geometry']], [32,64])
                for g in trial['geometry']:
                    for k in ('fixed', 'projected'):
                        self.assertEqual(g[k]['samples'], trial['observations'])
                        self.assertGreater(g[k]['floorMm'], -1e-6)
                        self.assertFalse(any(g[k]['counts'].values()))

    def test_closest(self):
        from scripts import nine_close
        result = d.b.read(nine_close.OUTPUT)
        self.assertEqual(result['sources'], nine_close.sources())
        self.assertEqual((result['kg'],result['shape']), (120,'tall'))
        self.assertEqual([r['mesh'] for r in result['results']], [32,64,128])
        for row in result['results']:
            self.assertEqual(row['gapMm'], row['bruteMm'])
            self.assertEqual((row['link'],row['pose'],row['part'],row['i']),
                             ('line','elbows-high','R forearm',0))
        self.assertAlmostEqual(result['results'][-1]['gapMm'],.58937,places=5)

    def test_weighted_position(self):
        links = np.array([[[0,0,0],[0,0,1]],[[0,0,1],[0,0,5]]])
        length, centre = d.centroid(links, np.eye(3))
        self.assertEqual(length, 5)
        np.testing.assert_allclose(centre, [0,2.5])
        base = d.p.pitch.Model(**d.b.read(d.p.OUTPUT)['cases'][0]['model'])
        m, shift = d.distribute(base, centre, 0.)
        for a, z in zip([m.eye, m.lower, *m.tips], [base.eye, base.lower, *base.tips]):
            np.testing.assert_allclose(a+shift[1:], z, rtol=0, atol=1e-12)
        self.assertAlmostEqual(m.upperMass+d.FRAME, base.upperMass)
