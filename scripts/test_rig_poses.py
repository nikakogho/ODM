"""Offline aggregate, direction and synthetic projection checks."""
from importlib.util import find_spec
import json
import unittest

import numpy as np

from scripts import rig_poses as rig


def matrix(pose):
    return np.array([pose['torsoUp'], pose['torsoRight'],
                     *(pose[side][part] for side in ('left','right') for part in rig.PARTS)])


class Poses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((rig.source.ROOT/'project/rig-poses.json').read_bytes())
        cls.poses = {p['id']:p for p in cls.data['poses']}

    def test_counts_and_axes(self):
        self.assertEqual(len(self.poses),16)
        self.assertEqual(self.data['hashes'],rig.source.PLAN['files'])
        for name, kept in [('01_02',3728),('01_04',4182)]:
            c = self.data['counts'][name]
            self.assertEqual(c['kept'],kept)
            self.assertEqual(c['omitted']+kept,c['total'])
            self.assertEqual(sum(p['byClip'][name] for p in self.poses.values()),kept)
            for key,v in c['checks'].items():
                self.assertGreater(v['median_mm'],0)
                self.assertEqual(v['positive'],4163 if name=='01_04' and key=='chestZ' else kept)

    def test_orthogonality_and_separation(self):
        previous = []
        for p in self.poses.values():
            self.assertEqual(p['n'],sum(p['byClip'].values()))
            self.assertGreaterEqual(p['n'],60)
            v = matrix(p)
            self.assertEqual(v.shape,(10,3))
            self.assertTrue(np.isfinite(v).all())
            np.testing.assert_allclose(np.linalg.norm(v,axis=1),1,atol=1e-8,rtol=0)
            self.assertAlmostEqual(np.dot(v[0],v[1]),0,delta=2e-8)
            self.assertGreater(np.cross(v[1],v[0])[2],0)
            for before in previous:
                angles = np.degrees(np.arccos(np.clip(np.sum(v*before,axis=1),-1,1)))
                self.assertGreater(np.sqrt(np.mean(angles**2)),14)
            previous.append(v)

    def test_laterality(self):
        for ident,side,other,i in [('left-step',4,8,0),('right-step',8,4,1)]:
            v = matrix(self.poses[ident])
            self.assertGreater(v[side,1],v[other,1])
            self.assertLess(v[side]@v[side+1],v[other]@v[other+1])
            reach = matrix(self.poses[['left-reach','right-reach'][i]])
            self.assertGreater(reach[side-2,1]+reach[side-1,1],0)
            self.assertLess(reach[other-2,1]+reach[other-1,1],0)
        for part in ('left','right'):
            self.assertGreater(self.poses['elbows-high'][part]['upperArm'][1],.5)
        for ident,side in [('left-turn',-1), ('right-turn',1)]:
            up,right = matrix(self.poses[ident])[:2]
            self.assertGreater(np.cross(right,up)[0]*side,0)

    def test_recording_subsets(self):
        by_clip = self.data['byRecording']
        self.assertEqual(set(by_clip),{'01_02','01_04'})
        for key, n, count in [('01_02',3728,9), ('01_04',4174,15)]:
            poses = by_clip[key]
            self.assertEqual(len(poses),count)
            self.assertEqual(sum(p['n'] for p in poses),n)
            self.assertEqual([p['id'] for p in poses],
                             [p['id'] for p in self.poses.values() if p['byClip'][key]>=30])
            for p in poses:
                full = self.poses[p['id']]
                self.assertEqual(p['label'],full['label'])
                self.assertEqual(p['n'],full['byClip'][key])
                self.assertEqual(p['n'],p['byClip'][key])
                self.assertEqual(p['n'],sum(p['byClip'].values()))
                v = matrix(p)
                np.testing.assert_allclose(np.linalg.norm(v,axis=1),1,atol=1e-8,rtol=0)
                self.assertAlmostEqual(np.dot(v[0],v[1]),0,delta=2e-8)
                if full['n']==p['n']:
                    self.assertEqual(p,full)
                else:
                    self.assertFalse(np.array_equal(v,matrix(full)))
        ids = [{p['id'] for p in poses} for poses in by_clip.values()]
        self.assertEqual(len(ids[0]&ids[1]),8)

    def test_projection_under_rotation_missing_data_and_translation(self):
        pts = dict(LBWT=[-1,0,0],RBWT=[1,0,0],RFWT=[2,2,0],LSHO=[-2,1,5],RSHO=[2,1,5],
                   LHEE=[-1,0,-5],RHEE=[1,0,-5],LTOE=[-1,2,-5],RTOE=[1,2,-5],
                   CLAV=[0,2,5],C7=[0,0,5])
        raw = {k:np.tile(pts.get(k,[0,0,0]),(2,1)).astype(float) for k in rig.LABELS}
        raw['RELB'][1,2]=np.nan
        rotated = {k:a[:,[2,0,1]]+np.array([85,300,400]) for k,a in raw.items()}
        p,c = rig.project(rotated)
        self.assertEqual(c['kept'],1)
        np.testing.assert_allclose(p['RSHO'],[[2,5,0]])
        np.testing.assert_allclose(p['RFWT'],[[2,0,1]])

    @unittest.skipUnless(find_spec('ezc3d') and all(
        (rig.source.ROOT/'tmp/pose-study'/(k+'.c3d')).is_file() for k in rig.source.PLAN['files']),
        'Requires local CMU recordings and ezc3d')
    def test_reproduction(self):
        self.assertEqual(rig.report(),self.data)


if __name__=='__main__':
    unittest.main()
