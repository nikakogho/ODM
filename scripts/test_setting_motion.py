"""Synthetic invariants and audit of the public motion summary."""
import unittest

import numpy as np

from scripts import setting_motion as study


class FrozenSettings(unittest.TestCase):
    def test_relative_minimum(self):
        a = np.array([[[.8,1.0],[.95,1.05]]])
        b = np.array([[[.9,1.6],[.85,1.15]]])
        both = study.combine(a,b)
        choice = both.mean(2)
        np.testing.assert_allclose(choice,[[1.2,1.]])
        self.assertAlmostEqual(study.menu.score(both,choice)[0],100/3)
        for x in np.linspace(.75,1.6,171):
            trial = np.array([[x,1.]])
            self.assertGreaterEqual(max(study.menu.score(q,trial)[0] for q in [a,b]),100/3-1e-8)

    def test_omitted_rows_and_pooling(self):
        # Each held-out target is closer to the opposite group.
        x = np.array([1.,1.2,1.9,2.,2.2,1.1])
        a = np.broadcast_to(x[:,None,None],(6,2,2)).copy()
        train = np.array([True,True,False]*2)
        group = np.array([0,0,0,1,1,1])
        restricted,free = study.fit(a,train,group,[1,1])
        np.testing.assert_allclose(restricted,[[1.1,1.1],[2.1,2.1]])
        np.testing.assert_allclose(free,restricted[::-1])
        a[~train] *= 3
        later,_ = study.fit(a,train,group,[1,1])
        np.testing.assert_allclose(later,restricted)

    def test_pairing(self):
        base = dict(standing=np.ones(4),motion=np.ones(4),motionPath=np.ones(4))
        new = {k:v.copy() for k,v in base.items()}
        new['standing'][:2] = .9
        new['motion'][1:] = 1.2
        new['motionPath'][2:] = 1.1
        result = study.paired(new,base)
        self.assertEqual(result['reversed'],1)
        self.assertEqual(result['bothWorse'],2)
        self.assertEqual(result['motion'],dict(better=0,worse=3,tie=1))

    def test_public_summary(self):
        result = study.read(study.OUTPUT)
        self.assertEqual(result['sources'],study.sources())
        self.assertEqual((result['n'],result['movingPoses']),(5428,16))
        self.assertEqual(sum(result['limitingFamily'].values()),5428)
        for sizes in result['allocation'].values():
            self.assertEqual(sum(sizes),9)
        scores = result['summary']
        for k,s in scores.items():
            self.assertEqual(len(result['byFold'][k]),5)
            for metric in ('median','p95','worst'):
                self.assertGreaterEqual(s['all'][metric],scores['hindsight']['all'][metric])
                for phase in ('motion','standing'):
                    self.assertGreaterEqual(s[phase][metric],s[phase+'Path'][metric])
        for r in result['vsRestricted'].values():
            self.assertEqual(r['standing']['worse'],0)
        for r in result['vsOne'].values():
            self.assertLessEqual(r['reversed'],r['standing']['better'])
            self.assertLessEqual(r['reversed'],r['motion']['worse'])
            for phase in ('motion','standing','motionPath'):
                self.assertEqual(sum(r[phase].values()),5428)


if __name__=='__main__':
    unittest.main()
