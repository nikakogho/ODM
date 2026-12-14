import json
import unittest
import numpy as np
from scripts import head_holdout as h, head_zero, head_trade


class HeadTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(191)
        # Arbitrary rigid triangles, rotations and translations.
        self.r = np.stack([np.linalg.qr(rng.normal(size=(3,3)))[0] for _ in range(24)])
        self.points = rng.normal(size=(4,3)) @ self.r.transpose(0,2,1)
        self.points += rng.normal(size=(24,1,3))

    def test_fixed_pivot(self):
        pivot = np.array([.1,.2,.3])
        centres = pivot+self.r@np.array([.2,1.,.1])
        np.testing.assert_allclose(h.fit_pivot(self.r,centres),pivot,atol=1e-10)
        with self.assertRaises(ValueError):
            h.fit_pivot(np.broadcast_to(np.eye(3), self.r.shape),centres)

    def test_fourth_marker_never_used_to_select_or_predict(self):
        train = self.points[:12],np.ones(12)
        test = self.points[12:],np.ones(12)
        for i in range(4):
            _, _, scores = h.compare(train,test,i,dict(base=.2,upper=.4))
            np.testing.assert_allclose(scores['moving'],np.zeros(12),atol=1e-10)
            altered = test[0].copy()
            altered[:,i,0] += 3
            _, _, other = h.compare(train,(altered,test[1]),i,dict(base=.2,upper=.4))
            np.testing.assert_allclose(other['moving'],np.full(12,3.),atol=1e-10)

    def test_recentering_changes_only_translation(self):
        entries = [dict(clip=c, rotation=np.eye(3).tolist(), shift=[v,0,0])
                   for c,v in [('a',2),('a',4),('b',-4),('b',0)]]
        rows = head_zero.centred(entries)
        self.assertEqual(rows[0]['deltas'],[[2,0,0],[.5,0,0],[-1,0,0]])
        self.assertEqual(rows[2]['deltas'][2],[-2,0,0])
        self.assertEqual(rows[3]['rotation'],entries[3]['rotation'])

    def test_one_body_warning_excludes_a_robust_resolution(self):
        rows = np.zeros((3,2,4),dtype=bool)
        rows[:,:,1] = True
        rows[1,1,0] = True
        rows[2,0,2] = True
        limbs = np.zeros((3,2,3),dtype=bool)
        limbs[0,:,2] = True
        result = head_trade.summary(rows,limbs)
        self.assertEqual(result['consistentBody'],2)
        self.assertEqual(result['half']['resolved'],1)
        self.assertEqual(result['short']['resolved'],2)
        self.assertEqual(result['short']['resolvedWithNewArm'],1)

    def test_saved_results(self):
        record = json.loads((h.ROOT/'project/head-holdout.json').read_bytes())
        self.assertEqual(record['complete']['n'],4*508)
        self.assertEqual(record['consistent']['n'],1893)
        for name,clip in record['clips'].items():
            self.assertNotEqual(name,clip['trainedOn'])
            for marker in clip['markers'].values():
                for subset in ('complete','consistent'):
                    v = marker[subset]
                    self.assertLess(v['moving']['median'],v['fitted']['median'])
