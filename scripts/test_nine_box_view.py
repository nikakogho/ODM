"""Independent checks of the projected whole reserve and its recorded conflict."""
from itertools import product
import unittest

import numpy as np

from scripts import nine_box_view as view


def vertices(mesh):
    return np.array(mesh['positions']).reshape(-1,3)


def basis(mesh):
    # Opposite face centres recover each projected local axis and its scale.
    # Panels recenter and scale each pose separately.
    faces = vertices(mesh).reshape(3,2,4,3).mean(axis=2)
    return faces.mean(axis=(0,1)), faces[:,1]-faces[:,0]


def penetrates(local, indices):
    """Clip each segment to three open slabs of the inset unit box."""
    faces = local[np.array(indices).reshape(-1,3)]
    start = faces.reshape(-1,3)
    delta = np.roll(faces,1,axis=1).reshape(-1,3) - start
    fixed = delta==0
    radius = .4999
    valid = np.all(~fixed | (abs(start)<radius),axis=1)
    scale = np.where(fixed,1,delta)
    a,b = (-radius-start)/scale,(radius-start)/scale
    enter = np.where(fixed,0,np.minimum(a,b)).max(axis=1)
    leave = np.where(fixed,1,np.maximum(a,b)).min(axis=1)
    return np.any(valid & (np.maximum(0,enter)<np.minimum(1,leave)))


class BoxOverlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = view.read(view.OUTPUT)
        cls.original = view.read('project/nine-high-view.json')
        cls.box = view.read('project/nine-box-witness.json')['box']
        cls.nominal = view.read('project/nine-elevation.json')['reserveL']

    def test_sources_and_poses(self):
        self.assertEqual(self.data['sources'],view.sources())
        variants = self.data['variants']
        self.assertEqual(set(variants),{'short','middle','tall'})
        for profile,poses in variants.items():
            self.assertEqual([p['id'] for p in poses],['stand','left-turn','right-turn','hand'])
            self.assertEqual([p['id'] for p in poses],[p['id'] for p in self.original[profile]])
            for pose in poses:
                self.assertEqual(len(pose['meshes']),1)
                self.check_reserve(pose['meshes'][0])

    def check_reserve(self,mesh):
        self.assertEqual((mesh['group'],mesh['color']),('reserve','#148276'))
        points = vertices(mesh)
        self.assertEqual(points.shape,(24,3))
        self.assertEqual(len(np.unique(points,axis=0)),8)
        self.assertTrue(np.isfinite(points).all())
        self.assertEqual(len(mesh['indices']),36)
        self.assertEqual(set(mesh['indices']),set(range(24)))
        self.assertTrue((np.linalg.norm(points[:,[0,2]],axis=1)<285).all())
        self.assertTrue((np.linalg.norm(points-[0,162,0],axis=1)<367.5).all())

    def test_corners_and_litres(self):
        lo,hi = np.array(self.box['lo']),np.array(self.box['hi'])
        self.assertEqual((lo.tolist(),hi.tolist()),([16,1,0],[22,22,7]))
        self.assertEqual(int(np.prod(hi-lo)),self.box['cells'])
        self.assertAlmostEqual(self.box['litres'],self.nominal*self.box['cells']/12**3)
        corners = np.array(list(product(*zip(lo,hi,strict=True))))
        offsets = (corners-[16,12,6])/12
        for profile,poses in self.data['variants'].items():
            for old,new in zip(self.original[profile],poses,strict=True):
                purple, = [m for m in old['meshes'] if m['group']=='reserve']
                self.assertEqual(purple['color'],'#8557bb')
                mesh, = new['meshes']
                origin,axes = basis(purple)
                center,sides = basis(mesh)
                expected = origin+offsets@axes
                actual = np.unique(vertices(mesh),axis=0)
                distances = np.linalg.norm(expected[:,None]-actual,axis=-1)
                # Coordinates in both projected reports are rounded to .001.
                self.assertLess(distances.min(axis=1).max(),.004)
                self.assertEqual(len(set(distances.argmin(axis=1))),8)
                np.testing.assert_allclose(center,expected.mean(axis=0),atol=.002,rtol=0)
                np.testing.assert_allclose(sides,axes*((hi-lo)/12)[:,None],atol=.003,rtol=0)
                volume = self.nominal*abs(np.linalg.det(sides)/np.linalg.det(axes))
                self.assertAlmostEqual(volume,self.box['litres'],delta=.0003)

    def test_conflict(self):
        scene = self.data['conflict']
        frame = view.read('project/nine-box-frames.json')['found']
        self.assertEqual((scene['id'],scene['profile'],scene['clip'],scene['frame']),
                         ('conflict','short','01_02',790))
        self.assertEqual((scene['profile'],scene['clip'],scene['frame']),
                         (frame['shape'],frame['clip'],frame['frame']))
        meshes = scene['meshes']
        self.assertEqual(len(meshes),48)
        reserve, = [m for m in meshes if m['group']=='reserve']
        self.check_reserve(reserve)
        center,axes = basis(reserve)
        marked = [m for m in meshes if m['color']=='#cd452b']
        self.assertCountEqual([m['name'] for m in marked],['R hand','R thumb'])
        self.assertCountEqual([m['name'] for m in marked],frame['common'])
        for m in (m for m in meshes if m['group']=='body'):
            # Transform projected points into the unit box. A vertex or an
            # interior edge point must enter strictly beyond rounding error.
            local = (vertices(m)-center)@np.linalg.inv(axes)
            self.assertEqual(penetrates(local,m['indices']),m['name'] in frame['common'],m['name'])
            if m['name'] in frame['common']:
                inside = np.any(np.max(abs(local),axis=1)<.4999)
                self.assertEqual(inside,not frame['coarse'][m['name']]['edge'])


if __name__=='__main__':
    unittest.main()
