"""Check the grouping algorithms against exhaustive small instances and saved aggregates."""
from itertools import combinations,product
import json
import unittest

import numpy as np

from scripts import size_spans as s


def cost(x,labels):
    widths = np.max([np.ptp(x[labels==k],axis=0) for k in set(labels)],axis=0)
    return max(widths/np.ptp(x,axis=0))


class Sizes(unittest.TestCase):
    def test_exhaustive(self):
        rng = np.random.default_rng(352)
        samples = [np.array(list(product((0,1),repeat=3)))]
        samples.extend(rng.integers(-5,7,size=(7,3)) for _ in range(30))
        for x in samples:
            best = min(cost(x,np.array([0,*bits])) for bits in product((0,1),repeat=len(x)-1))
            self.assertEqual(s.two(x)['fraction'],best)
            for score in (x[:,0],x[:,1]+x[:,2],np.zeros(len(x),dtype=int)):
                cuts = np.unique(score)[:-1]
                for n in (2,3):
                    best = min(cost(x,np.searchsorted(points,score))
                               for m in range(n) for points in combinations(cuts,m))
                    self.assertEqual(s.ordered(x,score,n)['fraction'],best)

    def test_saved(self):
        d = json.loads((s.ROOT/s.OUTPUT).read_bytes())
        self.assertEqual(d['sources'],s.sources())
        self.assertEqual(d['n'],5428)
        self.assertEqual(d['axes'],list(s.AXES))
        self.assertEqual(d['surveyHashes'],{k:v[1] for k,v in s.survey.fit_study.FILES.items()})
        spans = np.diff(d['rangesMm']).ravel()
        best = d['two']
        self.assertEqual(len(best['trials']),4)
        self.assertEqual(best['fraction'],min(v['width'] for v in best['trials'])/best['scale'])
        self.assertEqual(best['fraction'],184/212)
        self.assertEqual(d['midpoints']['thigh+torso']['fraction'],best['fraction'])
        for v in d['ordered'].values():
            self.assertGreaterEqual(v['2']['fraction'],best['fraction'])
            self.assertLessEqual(v['3']['fraction'],v['2']['fraction'])
            for n,r in v.items():
                self.assertLessEqual(len(r['counts']),int(n))
                self.assertEqual(sum(r['counts']),d['n'])
                self.assertEqual(r['worstMm'],np.max(r['spansMm'],axis=0).tolist())
                self.assertEqual(r['fraction'],max(r['worstMm']/spans))
        three = d['ordered']['thigh+torso']['3']
        self.assertEqual(three['fraction'],493/670)
        self.assertEqual(three['fraction'],min(r['3']['fraction'] for r in d['ordered'].values()))
        rows = d['sensitivity']
        self.assertEqual([r['mm'] for r in rows],list(range(51)))
        for key in ('two','three'):
            self.assertEqual(rows[0][key]['ambiguous'],0)
            self.assertTrue(np.all(np.diff([r[key]['ambiguous'] for r in rows])>=0))
            self.assertTrue(np.all(np.diff([r[key]['worstMm'] for r in rows],axis=0)>=0))
            for r in rows:
                self.assertEqual(r[key]['fraction'],max(r[key]['worstMm']/spans))
        self.assertEqual(rows[0]['three']['worstMm'],three['worstMm'])
        self.assertEqual(next(r['mm'] for r in rows if r['three']['fraction']>=best['fraction']),9)
        self.assertEqual(next(r['mm'] for r in rows if r['three']['fraction']>=r['two']['fraction']),23)
        self.assertEqual(sum(f['n'] for f in d['folds']),d['n'])
        for key,expected in [('outsideSelected',[5,11,17]),('outsideAll',[5,8,10])]:
            counts = [[v[key] for v in f['sizes']] for f in d['folds']]
            self.assertEqual(np.sum(counts,axis=0).tolist(),expected)
        for f in d['folds']:
            self.assertLess(f['sizes'][2]['fraction'],best['fraction'])
            for r in f['sizes']:
                self.assertLessEqual(r['outsideAll'],r['outsideSelected'])
                self.assertEqual(r['fraction'],max(r['expandedMm']/spans))
