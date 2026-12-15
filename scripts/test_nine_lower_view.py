"""Check the lower pair against the archived pelvis overlays, pose by pose."""
from itertools import product
from math import cbrt
import unittest

import numpy as np

from scripts import nine_lower_view as study


def points(mesh):
    return np.asarray(mesh['positions']).reshape(-1,3)


class LowerView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.grid = study.read('project/nine-lower-map.json')
        cls.cubes = study.read('project/nine-reserve.json')
        cls.poses = study.read('project/nine-reserve-view.json')
        # The fourth pose stores its original pelvis pair in the hand overlay.
        cls.high = study.read('project/nine-high-view.json')

    def test_schema(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(set(self.data['variants']),{'short','middle','tall'})
        for poses in self.data['variants'].values():
            self.assertEqual([pose['id'] for pose in poses],['stand','left-turn','right-turn','hand'])
            for pose in poses:
                self.assertEqual(len(pose['meshes']),2)
                for mesh in pose['meshes']:
                    self.assertEqual((mesh['group'],mesh['color']),('reserve','#e49b25'))
                    vertices = points(mesh)
                    self.assertEqual(vertices.shape,(24,3))
                    self.assertEqual(np.unique(vertices,axis=0).shape,(8,3))
                    self.assertTrue(np.isfinite(vertices).all())
                    self.assertEqual(len(mesh['indices']),36)
                    self.assertEqual(set(mesh['indices']),set(range(24)))
                    self.assertTrue((np.linalg.norm(vertices[:,[0,2]],axis=1)<285).all())
                    self.assertTrue((np.linalg.norm(vertices-[0,162,0],axis=1)<367.5).all())

    def test_guarded_cells(self):
        ref, = [r for r in self.grid['rows'] if (r['shape'],r['mask'])==('common','guarded')]
        blocked = int(ref['blockedHex'],16)
        self.assertEqual(self.grid['dims'],[48,24,24])
        self.assertEqual(self.grid['offsets'],[-24,-12,-12])
        # Half-open grid extents of the guarded pair in the offset comparison.
        for x,y,z in product(range(9),range(5,21),range(3)):
            for column in (x,47-x):
                self.assertFalse(blocked>>(column+48*(y+24*z)) & 1)
        self.assertAlmostEqual(2*9*16*3*self.grid['stepMm']**3/1e6,2.119300460674009)

    def test_pelvis_registration_and_size(self):
        # Reconstruct cell centres and the uniform shrink without the exporter.
        centres = self.grid['originMm']+self.grid['stepMm']*np.array(
            [[-19.5,1.,-10.5],[19.5,1.,-10.5]])
        size = self.grid['stepMm']*np.array([9.,16.,3.])*cbrt(1.90/2.119300460674009)
        comparison = study.read('project/nine-lower-offset.json')
        self.assertEqual(comparison['representativeL'],1.90)
        for b,centre in zip(comparison['representative'],centres,strict=True):
            np.testing.assert_allclose(b['centerMm'],centre,atol=1e-9,rtol=0)
            np.testing.assert_allclose(2*np.array(b['halfMm']),size,atol=1e-9,rtol=0)
        np.testing.assert_allclose(comparison['shiftMm'],centres.mean(axis=0)-self.grid['originMm'],
                                   atol=1e-9,rtol=0)
        signs = np.array(list(product((-1,1),repeat=3)))
        for control in self.cubes['rows']:
            profile = control['shape']
            poses = self.data['variants'][profile]
            previous = [p['meshes'] for p in self.poses[profile]]
            previous.append(self.high[profile][-1]['alternatives']['sides'])
            pivot = np.array([0.,57.,0.])*control['statureMm']/640
            for pose,prior in zip(poses,previous,strict=True):
                with self.subTest(shape=profile,pose=pose['id']):
                    # Each scene has a distinct scale and vertical translation.
                    # Use the original side pair's centroid spacing to recover both.
                    base = np.array([points(m).mean(axis=0) for m in prior])
                    mm = np.array(control['centresMm'])
                    scale = (base[1,0]-base[0,0])/(mm[1,0]-mm[0,0])
                    self.assertGreater(scale,0.)
                    offset = (base-mm*scale).mean(axis=0)
                    local = [(points(m)-offset)/scale-pivot for m in pose['meshes']]
                    left,right = sorted(local,key=lambda p:p[:,0].mean())
                    measured = []
                    for vertices,target in zip((left,right),centres,strict=True):
                        actual = np.unique(vertices,axis=0)
                        expected = target+signs*size/2
                        # Both reference and output are rounded to .001 view units.
                        distances = np.linalg.norm(expected[:,None]-actual,axis=-1)
                        self.assertLess(distances.min(axis=1).max(),.006)
                        self.assertEqual(len(set(distances.argmin(axis=1))),8)
                        dimensions = np.ptp(actual,axis=0)
                        np.testing.assert_allclose(dimensions,size,atol=.005,rtol=0)
                        np.testing.assert_allclose(actual.mean(axis=0),target,atol=.005,rtol=0)
                        measured.append(np.prod(dimensions)/1e6)
                    np.testing.assert_allclose(left.mean(axis=0)*[-1,1,1],
                                               right.mean(axis=0),atol=.005,rtol=0)
                    self.assertAlmostEqual(sum(measured),1.90,delta=.0003)


if __name__=='__main__':
    unittest.main()
