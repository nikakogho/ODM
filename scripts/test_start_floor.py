"""Check straight-leg bounds, paired starts and initial foot projections."""
import unittest

import numpy as np

from scripts import level_hold as level

s = level.floor


class StartPlane(unittest.TestCase):
    def test_straight_reach(self):
        for v in s.shapes().values():
            vectors = np.array(v['vectors'])
            lengths = np.array(v['lengths'])
            # Vertical extension never exceeds combined segment length.
            for axis in np.eye(3):
                e = s.extension(v,axis)
                np.testing.assert_allclose(vectors@axis-e,-lengths)
                self.assertTrue((e>=0).all())
            raw = np.array(v['dense'])
            self.assertEqual(raw.shape,(2,384,3))
            z = s.min_gap(raw,[[0,1,0]],[1000])
            np.testing.assert_allclose(z[:,0],1000+raw[:,:,1].min(axis=1))

    def test_replay(self):
        d = s.read(s.OUTPUT)
        self.assertEqual(d['sources'],s.sources())
        self.assertEqual(sum(r['count'] for r in d['cases']),1683)
        shapes = s.shapes()
        for r in d['cases']:
            self.assertEqual(set(r['profiles']),set(shapes))
            for name,x in r['profiles'].items():
                raw = np.array(shapes[name]['dense'])
                gap = r['jointHeightMm']+(raw@r['up']).min(axis=1)
                np.testing.assert_allclose(gap,x['startMm'])
                np.testing.assert_allclose(gap-x['extraMm'],x['straightGapMm'])
                self.assertLess(x['meshDiffMm'],1e-6)
                self.assertGreaterEqual(x['closestPoseMm'],min(x['straightGapMm'])-1e-6)
                self.assertGreater(x['lowestMm'],86.)
                self.assertLess(max(x['extraMm']),2.5)
        self.assertAlmostEqual(d['minStraightGapMm'],84.488,places=3)
        self.assertAlmostEqual(d['maxMm'],296.388,places=3)

    def test_common_floor(self):
        shapes = s.shapes()
        with s.frame.replay.inputs() as dirs:
            for kg in (60,90,120):
                cfg = s.hold.config(dirs['reference'],kg,.001)
                for key in level.PLAN['drawings']:
                    changed,delta = level.level(cfg,kg,shapes[key]['dense'])
                    self.assertGreater(delta,0)
                    pos = changed['geometry']['initial_com_world_m']
                    self.assertAlmostEqual(pos[1]+delta/1000,cfg['geometry']['initial_com_world_m'][1],places=12)
                    pos[1] = cfg['geometry']['initial_com_world_m'][1]
                    self.assertEqual(changed,cfg)


if __name__=='__main__':
    unittest.main()
