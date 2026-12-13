"""Offline geometry and integrity tests. No survey records required."""
from hashlib import sha256
import json
import unittest
import numpy as np

from scripts import arm_reach as a


class Geometry(unittest.TestCase):
    def test_endpoints_and_interior(self):
        points = np.array([[0.,-1.,0.],[0.,2.,0.],[0.,.5,1.]])
        lines = np.array([[[0.,0.,0.],[0.,1.,0.]],[[0.,1.,0.],[0.,0.,0.]]])
        np.testing.assert_allclose(a.distances(points,lines),1.)

    def test_random_scalar_crosscheck(self):
        rng = np.random.default_rng(44)
        lines = rng.normal(size=(15,2,3))
        points = rng.normal(size=(27,3))
        reference = np.array([[a.scalar(p,line) for line in lines] for p in points])
        np.testing.assert_allclose(a.distances(points,lines),reference,atol=1e-12,rtol=0)

    def test_tolerance_and_rounding(self):
        np.testing.assert_equal(a.replay_mass(np.array([600,649,650,1150,1200])),[60,60,70,120,120])
        margin = np.array([[-1.,1.],[0.,0.],[.1,.1],[-1.,-1.],[a.EPS,-1.]])
        self.assertEqual(a.count(margin),dict(any_frame=3,every_frame=1,never=1,borderline=1,
                                             near_at_least_once=2))

    def test_shoulders_and_depth(self):
        # Artificial records. A vertical line 20 cm to the side and aligned
        # in depth is within 21 cm, moving the shoulder 10 cm in depth changes that.
        lines = np.array([[[.4,0.,0.],[.4,1.,0.]]]*2)
        row = np.array([[700,400,1400,1000,210,200]])
        result = a.group(row,lines)
        self.assertEqual(result['changed'],1)
        self.assertEqual(result['middle']['every_frame'],1)
        self.assertEqual(result['back']['never'],1)
        self.assertEqual(result['front']['never'],1)
        row[0,1] = 800
        with self.assertRaises(ValueError):
            a.group(row,lines)

    def test_receipt(self):
        d = json.loads(a.DATA.read_bytes())
        for path,expected in d['sources'].items():
            self.assertEqual(sha256((a.ROOT/path).read_bytes()).hexdigest(),expected)
        self.assertEqual(d['survey_hashes'],{k:v[1] for k,v in a.fit_study.FILES.items()})
        self.assertEqual(d['endpoints_n'],{'60':5,'120':2})
        self.assertEqual(sum(r['frames'] for r in d['bands']),3697)
        self.assertEqual([r['kg'] for r in d['bands']],list(range(60,121,10)))
        for r in [d['total'],*d['bands']]:
            self.assertEqual(r['down_excluded'],r['n'])
            for k in a.DEPTHS:
                s = r[k]
                self.assertEqual(s['any_frame']+s['never']+s['borderline'],r['n'])
                self.assertLessEqual(s['every_frame'],s['any_frame'])
                if r is d['total']:
                    for key in s:
                        self.assertEqual(s[key],sum(b[k][key] for b in d['bands']))
        self.assertEqual(d['total']['middle']['every_frame'],5428)
        self.assertEqual(d['total']['changed'],8)
