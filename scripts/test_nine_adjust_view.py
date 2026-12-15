"""Recover the blue pair from the archived gold controls without motion recordings."""
from itertools import product
import unittest

import numpy as np

from scripts import nine_adjust_view as view


def vertices(mesh):
    return np.array(mesh['positions']).reshape(-1,3)


class AdjustedView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = view.read(view.OUTPUT)
        cls.fixed = view.read(view.lower.OUTPUT)['variants']
        cls.original = view.read(view.lower.study.OUTPUT)['representative']
        cls.field = view.read(view.adjust.BASE)
        cls.source = view.read(view.adjust.OUTPUT)

    def test_sources_and_cells(self):
        self.assertEqual(self.data['sources'],view.sources())
        self.assertEqual(self.source['selected'],'height')
        self.assertEqual(self.field['dims'],[48,24,24])
        self.assertEqual(set(self.data['variants']),{'short','middle','tall'})
        masks = view.read(view.adjust.FIELD)['individual']
        for shape,y0 in [('short',1),('middle',3),('tall',0)]:
            blocked = int(masks[shape],16)
            for x,y,z in product(range(3), range(y0,y0+17), range(6)):
                for side in (x,47-x):
                    self.assertFalse(blocked>>(side+48*(y+24*z)) & 1)
            step = self.field['stepMm']
            for sign,item in zip((-1,1),self.source['chosen'][shape],strict=True):
                mm = self.field['originMm']+step*np.array([sign*22.5,y0-3.5,-9.])
                np.testing.assert_allclose(item['centerMm'],mm,rtol=0,atol=1e-9)
                np.testing.assert_allclose(item['halfMm'],step*np.array([1.5,8.5,3.]),rtol=0,atol=1e-9)

    def test_projection_and_winding(self):
        for shape,poses in self.data['variants'].items():
            self.assertEqual([p['id'] for p in poses],['stand','left-turn','right-turn','hand'])
            for pose in poses:
                self.assertEqual(len(pose['meshes']),2)
                for mesh in pose['meshes']:
                    self.assertEqual((mesh['group'],mesh['color']),('reserve','#497dde'))
                    points = vertices(mesh)
                    self.assertEqual(points.shape,(24,3))
                    self.assertEqual(np.unique(points,axis=0).shape,(8,3))
                    self.assertTrue((np.linalg.norm(points[:,[0,2]],axis=1)<285).all())
                    self.assertTrue((np.linalg.norm(points-[0,162,0],axis=1)<367.5).all())
                    triangles = np.array(mesh['indices']).reshape(12,3)
                    self.assertEqual(set(triangles.flat),set(range(24)))
                    a,b,c = points[triangles].transpose(1,0,2)
                    normals = np.cross(b-a,c-a)
                    self.assertTrue((np.sum(normals*(a-points.mean(axis=0)),axis=1)>0).all())
                    normals /= np.linalg.norm(normals,axis=1)[:,None]
                    saved = np.array(mesh['normals']).reshape(-1,3)
                    for corner in triangles.T:
                        np.testing.assert_allclose(saved[corner],normals,rtol=0,atol=.001)

    def test_corners_and_volume(self):
        # Derive an independent scale and translation from the two archived
        # centres on each pose. Both views round coordinates to .001 units.
        reference = np.array([item['centerMm'] for item in self.original])
        signs = np.array(list(product((-1,1),repeat=3)))
        for shape,poses in self.data['variants'].items():
            for pose,prior in zip(poses,self.fixed[shape],strict=True):
                with self.subTest(shape=shape,pose=pose['id']):
                    self.assertEqual(pose['id'],prior['id'])
                    centres = np.array([vertices(m).mean(axis=0) for m in prior['meshes']])
                    scale = np.ptp(centres[:,0])/np.ptp(reference[:,0])
                    offset = (centres-scale*reference).mean(axis=0)
                    total = 0
                    for mesh,item in zip(pose['meshes'],self.source['chosen'][shape],strict=True):
                        corners = (np.unique(vertices(mesh),axis=0)-offset)/scale
                        target = item['centerMm']+signs*item['halfMm']
                        np.testing.assert_allclose(corners,target,rtol=0,atol=.006)
                        total += np.prod(np.ptp(corners,axis=0))/1e6
                    self.assertAlmostEqual(total,1.50117115964409,delta=.0003)


if __name__=='__main__':
    unittest.main()
