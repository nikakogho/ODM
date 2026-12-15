"""Test changes of origin, equilibrium endpoints and lower placement exclusions."""
import unittest
from scripts import nine_thigh as thigh, nine_pelvis as p


class Pelvis(unittest.TestCase):
    def test_mass_and_endpoints(self):
        d = p.read(p.OUTPUT)
        self.assertEqual(d['sources'],p.sources())
        self.assertEqual(d['controls'],dict(centred=9,rear=5,forward=9))
        self.assertEqual(d['lowerKg']+d['upperKg'],30)
        self.assertGreater(d['excludedHeavy']['beforeHarnessKg'],30)
        self.assertEqual(len(d['rows']),9)
        self.assertEqual(d['validations'],177)
        self.assertLess(max(d['largest'].values()),1e-7)
        for row in d['rows']:
            for name,w in row['windows'].items():
                self.assertAlmostEqual(w['start']['sharePct'],10)
                if w['end'] is None:
                    self.assertEqual((name,row['kg'],row['shape']),('rear',120,'short'))
                    self.assertLess(w['start']['wallMm'],-2.7)
                else:
                    self.assertAlmostEqual(w['end']['wallMm'],0,places=5)
                    self.assertGreater(w['end']['angle'],w['start']['angle'])
                if name!='rear':
                    self.assertGreater(w['midpoint']['wallMm'],0)
        self.assertEqual(p.summary(d['rows']),d['summary'])
        self.assertIsNone(d['fitVerified'])

    def test_translation(self):
        base = p.path.pitch.Model(**p.read(p.path.OUTPUT)['cases'][0]['model'])
        m,delta = p.recenter(base,-100,245)
        for v,w in zip([base.eye,*base.tips],[m.eye,*m.tips],strict=True):
            for i in (0,1):
                self.assertAlmostEqual(v[i]-base.lower[i],w[i]-m.lower[i])
                self.assertAlmostEqual(w[i]+delta[i+1],v[i])

    def test_full_band_needed(self):
        lo = dict(depthMm={'0':200,'-200':220})
        hi = dict(depthMm={'0':400,'-200':420})
        spans = [[[190,430]] for _ in range(100)]
        self.assertEqual(thigh.covered(spans,lo,hi),[])
        spans[0] = [[190,400.1]]
        spans[-1] = [[220,430]]
        self.assertEqual(thigh.covered(spans,lo,hi),[0,99])

    def test_short_counterexample(self):
        d = p.read(thigh.OUTPUT)
        self.assertEqual(d['sources'],thigh.sources())
        self.assertEqual((d['shape'],d['kg']),('short',60))
        self.assertEqual({(r['grid'],r['waistIndex']) for r in d['channels']},
                         {(n,j) for n in (28,56) for j in (0,1)})
        for r in d['channels']:
            self.assertEqual(r['paired']+r['firstSingle']+r['secondSingle'],330)
            for v in r['findings'].values():
                self.assertGreater(v['referenceOpen'],0)
                self.assertEqual(v['openBands'],[])
            for v in r['midpointHits'].values():
                self.assertEqual([x['pose'] for x in v],['forward-lean'])
