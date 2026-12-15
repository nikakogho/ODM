"""Regression tests for the paired virtual transfers and their last loaded samples."""
import unittest

from scripts import split_motion as study


class SplitMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.runs = cls.data['runs']

    def test_inputs(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        self.assertEqual((d['wearerKg'], d['profile'], d['gearKg'], d['mu']), (120, 'short', 30, .3))
        self.assertIsNone(d['installedKg'])
        self.assertIsNone(d['fitVerified'])
        self.assertEqual(len(self.runs), 4)
        self.assertEqual({(r['lowerKg'], r['dt']) for r in self.runs},
                         {(m, dt) for m in (7.01, 8.04066) for dt in (.0005, .00025)})

    def test_control(self):
        originals = study.read(study.shapes.OUTPUT)['runs']
        for r in self.runs:
            self.assertEqual(r['start']['edge'], 'both')
            self.assertEqual((r['endS'], r['stop']), (3., None))
            self.assertTrue(all(r['checks'].values()))
            self.assertLess(r['stats']['maxResidualJ'], .0016)
            self.assertLess(r['stats']['maxDepthMm'], 1e-6)
            self.assertLess(r['stats']['maxAccelError'], 1e-7)
            self.assertGreater(r['stats']['minWeakShareFree'], .37)
            self.assertEqual([a[0] for a in r['angles']], list(range(0, 3001, 25)))
            if r['layout'] == 'prior':
                old, = [v for v in originals if (v['profile'], v['kg'], v['dt']) == ('short', 120, r['dt'])]
                self.assertEqual(r['controlSamples'], 121)
                self.assertEqual(r['events'], old['events'])
                self.assertEqual(r['finalGapMm'], old['trace'][120]['gapMm'])
            else:
                self.assertEqual(r['controlSamples'], 0)

    def test_floor(self):
        for r in self.runs:
            self.assertEqual([e['edge'] for e in r['edges']], ['both', 'front', 'free'])
            self.assertEqual([e['mode'] for e in r['events']], ['stick', 'slide', 'free'])
            frames = r['lastWindow']
            self.assertEqual(len(frames), round(.025/r['dt'])+1)
            self.assertEqual(frames[-2], r['finalContact'])
            self.assertEqual(frames[-1]['ms'], r['releaseMs'])
            self.assertEqual(frames[-1]['totalN'], 0)
            for a, b in zip(frames, frames[1:]):
                self.assertAlmostEqual(b['ms']-a['ms'], 1000*r['dt'])
                self.assertEqual(a['edge'], 'front')
                self.assertGreater(a['frontN'], 0)
                self.assertEqual(a['rearN'], 0)
                self.assertAlmostEqual(a['totalN'], a['frontN'])
            for crossing in r['brackets']:
                a, b = crossing['samples']
                self.assertGreater(a['totalN'], crossing['targetN'])
                self.assertLessEqual(b['totalN'], crossing['targetN'])
                self.assertEqual(frames[frames.index(a)+1], b)
                if r['dt'] == .00025:
                    self.assertEqual(b['edge'], 'front')

    def test_resolution(self):
        for dt in (.0005, .00025):
            a, b = sorted((r for r in self.runs if r['dt'] == dt), key=lambda r: r['lowerKg'])
            self.assertAlmostEqual(a['start']['paidMm'], b['start']['paidMm'])
            self.assertAlmostEqual(b['matchedMm']-a['matchedMm'], .03511280)
            self.assertAlmostEqual(b['events'][1]['s']-a['events'][1]['s'], -.002)
            self.assertEqual(b['releaseMs']-a['releaseMs'], 0 if dt == .0005 else .25)
            self.assertLess(abs(a['finalGapMm']-b['finalGapMm']), .045)
            self.assertTrue(all(10 < r['finalGapMm'] < 10.13 for r in (a, b)))
