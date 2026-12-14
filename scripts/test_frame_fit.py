"""Public checks for the six fixed-frame overlays."""
import unittest

import numpy as np

from scripts import frame_fit as f


class FrameFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = f.READ(f.OUTPUT)

    def test_identity(self):
        self.assertEqual(self.d['sources'],f.sources())
        pairs = f.READ(f.a.run.OUTPUT)['pairs']
        self.assertEqual(len(self.d['runs']),6)
        for c,p in zip(self.d['runs'],pairs,strict=True):
            r = p['runs'][1]
            self.assertEqual((c['mode'],c['kg'],c['dt']),(r['mode'],r['kg'],.00025))
            self.assertEqual(c['observations']+c['duplicates'],r['sampled']['count'])
            self.assertAlmostEqual(c['offset'][1],105.76033,places=4)
            self.assertLess(c['maxJointMm'],1e-6)
            R,s = f.registration(c['kg'])
            self.assertAlmostEqual(np.linalg.det(R),1.)
            np.testing.assert_allclose(R.T@R,np.eye(3),atol=1e-12)
        self.assertEqual(sum(c['observations'] for c in self.d['runs']),3338)

    def test_overlays(self):
        earlier = []
        for mesh in ('32','64'):
            flags,top,belt = [],[],[]
            for c in self.d['runs']:
                q = self.d['results'][mesh][str(c['kg'])][c['mode']]
                for name,poses in q.items():
                    self.assertCountEqual(poses,f.POSES)
                    for pose,r in poses.items():
                        masks = r['flags']
                        flags.append(masks)
                        self.assertEqual(len(masks),13)
                        self.assertEqual(r['direct'],sum(bool(x&223) for x in masks.values()))
                        self.assertEqual(r['viaBelt'],sum(bool(x&253) for x in masks.values()))
                        if name=='joint':
                            self.assertEqual(r['direct'],0)
                            self.assertGreater(r['wall']['mm'],23)
                            self.assertGreater(r['floor']['mm'],80)
                            if pose=='arms-low':
                                belt.extend(r['crossings']['belt'])
                            if pose=='hands-in' and c['kg']==120 and c['mode']=='reference':
                                a = r['arm']
                                self.assertEqual((a['link'],a['profile']),('top','chest-broad'))
                                self.assertAlmostEqual(a['mm'],25.36 if mesh=='32' else 25.21,places=2)
                            else:
                                self.assertEqual(r['arm'],{'mm':31})
                        else:
                            top.extend(r['crossings'].get('top',[]))
            self.assertEqual(len(top),7)
            self.assertEqual(len(belt),77)
            for hits,pose in ((top,'hands-in'),(belt,'arms-low')):
                self.assertTrue(all(h['group']==pose and h['frames']>0 for h in hits))
            if earlier:
                self.assertEqual(earlier,flags)
            earlier = flags
