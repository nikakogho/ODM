"""Verify the frozen standing rule, aggregation, and paired controls without publishing rows."""
from hashlib import sha256
import json
import unittest

import numpy as np

from scripts import panel_pilot as study


class PanelPilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_draw_and_ties(self):
        draw = study.indices(5428)
        self.assertEqual(len(set(draw)),64)
        self.assertEqual(sha256(json.dumps(draw).encode()).hexdigest(),
                         '32d65b8c7d74e33b11fecc8ff2d1ea763a4a6b58a5d56a4f026575129c749724')
        self.assertEqual(study.choose(1.,1.),'uniform')
        self.assertEqual(study.choose(1.,1.-.5e-6),'uniform')
        self.assertEqual(study.choose(1.,1.-2e-6),'separate')

    def test_paired_losses(self):
        data = study.summarize([dict(uniform=[2.,6.],separate=[3.,1.],pick='uniform'),
                                dict(uniform=[7.,7.],separate=[3.,3.],pick='separate'),
                                dict(failed='drawing')])
        self.assertEqual((data['paired'],data['total'],data['changedWinner']),(2,3,1))
        self.assertEqual(data['failures'],{'drawing':1})
        picked = data['comparisons']['upright']
        self.assertEqual((picked['misses'],picked['ever']),(1,1))
        self.assertEqual((picked['meanLoss'],picked['worstLoss']),(1.25,5.))
        self.assertEqual(data['versus']['separate']['meanChange'],1.)
        self.assertEqual(data['versus']['uniform']['betterOnAll'],1)
        self.assertEqual(data['versus']['separate']['worseOnAny'],1)

    def test_controls_and_privacy(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual((self.data['eligible'],self.data['controls']),(5428,13))
        self.assertIsNone(self.data['fitVerified'])
        self.assertIsNone(self.data['materialStrain'])
        p = self.data['pilot']
        self.assertEqual((p['paired'],p['total'],p['pickedSeparate'],p['changedWinner']),(64,64,49,6))
        self.assertFalse(p['failures'])
        self.assertEqual(len(p['cases']),4)
        self.assertNotIn('drawings',p)
        for key,summary in p['comparisons'].items():
            cases = [c[key] for c in p['cases']]
            self.assertEqual(summary['misses'],sum(c['misses'] for c in cases))
            self.assertAlmostEqual(summary['meanPeak'],np.mean([c['meanPeak'] for c in cases]))
            self.assertEqual(summary['worstPeak'],max(c['worstPeak'] for c in cases))
            self.assertEqual(summary['worstLoss'],max(c['worstLoss'] for c in cases))
            self.assertLessEqual(summary['ever'],summary['misses'])
        rule, separate = (p['comparisons'][k] for k in ('upright','separate'))
        self.assertEqual((rule['ever'],separate['ever']),(18,12))
        self.assertGreater(rule['meanPeak'],separate['meanPeak'])
        self.assertLess(rule['worstPeak'],separate['worstPeak'])
        self.assertAlmostEqual(rule['meanPeak']-separate['meanPeak'],p['versus']['separate']['meanChange'])

    def test_resize(self):
        data = study.ends.grids()
        base = np.array(next(r for r in data['drawings'] if r['id']=='middle')['original'])
        prior = {r['id']:r for r in study.read(study.study.OUTPUT)['drawings']}
        for d in data['drawings']:
            pair = prior[d['id']]['runs'][0]['uprightChoice']['pair']
            np.testing.assert_allclose(study.scale(base,*pair),d['separate'],atol=1e-10,rtol=0)
