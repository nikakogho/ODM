"""Check grouping, choices and holdout arithmetic using public aggregates."""
from itertools import product
import unittest

import numpy as np

from scripts import panel_split as p

s = p.panels


class PanelGroups(unittest.TestCase):
    def test_small_instances(self):
        rng = np.random.default_rng(355)
        for _ in range(16):
            v = rng.uniform(.1,3.,size=(8,4))
            def loss(mask):
                if mask.all() or not mask.any():
                    return 1.
                return max(np.maximum(np.ptp(v[mask],axis=0),np.ptp(v[~mask],axis=0))/np.ptp(v,axis=0))
            best = min(loss(np.array([False,*bits])) for bits in product((True,False),repeat=7))
            self.assertAlmostEqual(min(r['fraction'] for r in p.unrestricted(v)),best)
            labels = rng.permutation([1,1,2,3,3,4,4,4])
            cut = p.choose(v,labels)
            self.assertAlmostEqual(cut['fraction'],min(loss(labels<=k) for k in range(1,4)))
            self.assertAlmostEqual(cut['fraction'],loss(labels<=cut['limit']))

    def test_frozen_ranges(self):
        # Omitted extreme changes the combined spread and counts as a miss in its assigned family.
        v = np.array([[1.,2.,1.,2.],[2.,1.,1.,2.],[3.,2.,2.,1.],[4.,1.,1.,1.],[6.,2.,2.,1.]])
        d = s.check_fold(v,np.array([0,0,1,1,1]),np.arange(5)<4,2)
        self.assertEqual(d['outside'],[1,0,0,0])
        self.assertEqual(d['outsideEither'],[1,0])
        self.assertEqual(d['combinedWidth'],[3,1,1,0])

    def test_public_data(self):
        old = s.read(s.OUTPUT)
        self.assertEqual(old['sources'],s.sources())
        reference = s.read(s.choice.PREVIOUS)
        for index,r in enumerate(old['summaries']):
            self.assertEqual(r['groups'],index+1)
            self.assertEqual(sum(r['sizes']),5428)
            self.assertEqual(r['worst'],np.max(r['ranges'],axis=0).tolist())
            self.assertTrue(np.all(np.array(r['central'])<=r['worst']))
            self.assertEqual([q['n'] for q in r['folds']],[q['n'] for q in reference['folds']])
            for q in r['folds']:
                for j,m in enumerate(q['outsideEither']):
                    a,b = q['outside'][2*j:2*j+2]
                    self.assertTrue(max(a,b)<=m<=a+b)
        one,two,three = old['summaries']
        self.assertEqual(two['worst'][1],three['worst'][1])
        self.assertEqual(max(q['combinedWidth'][1] for q in three['folds']),one['worst'][1])
        new = p.read(p.OUTPUT)
        self.assertEqual(new['sources'],p.sources())
        limit = min(r['fraction'] for r in new['bounds'])
        self.assertLessEqual(limit,max(np.array(two['worst'])/one['worst'])+1e-12)
        self.assertEqual(len(new['folds']),5)
        for q in [new['complete'],*new['folds']]:
            self.assertEqual(len(q['candidates']),len(p.FIELDS))
            self.assertEqual(q['best'],min(q['candidates'],key=lambda d:d['fraction'])['field'])
            self.assertGreaterEqual(max(q['retained'])+1e-12,limit)
            if 'heldOut' in q:
                np.testing.assert_allclose(q['retained'],np.array(q['heldOut']['combinedWidth'])/one['worst'])

    def test_three_bands(self):
        from scripts import panel_bands as b
        from itertools import combinations
        rng = np.random.default_rng(353)
        for _ in range(24):
            v = rng.uniform(.2,3.,size=(12,4))
            field = rng.permutation([0,0,1,1,2,2,3,4,5,6,7,8])
            def cost(cuts):
                labels = np.searchsorted(cuts,field)
                return max(np.max([np.ptp(v[labels==k],axis=0) for k in range(3)],axis=0)/np.ptp(v,axis=0))
            result = b.choose(v,field)
            self.assertEqual(result['fraction'],min(cost(c) for c in combinations(range(8),2)))
            self.assertEqual(result['fraction'],cost(result['limits']))
        d = b.read(b.OUTPUT)
        self.assertEqual(d['sources'],b.sources())
        two = p.read(p.OUTPUT)
        for r,q in zip([d['complete'],*d['folds']],[two['complete'],*two['folds']],strict=True):
            self.assertEqual(sum(r['counts']),5428)
            self.assertEqual(r['best'],min(r['candidates'],key=lambda x:x['fraction'])['field'])
            for a,t in zip(r['candidates'],q['candidates'],strict=True):
                self.assertEqual(a['field'],t['field'])
                self.assertLessEqual(a['fraction'],t['fraction'])
                self.assertLess(a['limits'][0],a['limits'][1])
                self.assertEqual(a['fraction'],max(a['retained']))
