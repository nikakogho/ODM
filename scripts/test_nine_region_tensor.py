"""Offline full-inertia checks for the two archived uniform mirrored regions."""
from hashlib import sha256
from itertools import product
from math import cos, hypot, sin, sqrt
from pathlib import Path
import unittest

import numpy as np

from scripts import nine_region_tensor as study


def sample_cubes(field,angle):
    # Two-point Gauss quadrature on each cube axis integrates quadratic
    # inertia terms exactly. Expand both halves before rotating into the body.
    left = np.array(field['cells'],dtype=float)
    right = left.copy()
    right[:,0] = field['dims'][0]-1-left[:,0]
    cells = np.concatenate((left,right))
    nodes = np.array(list(product((.5-.5/sqrt(3),.5+.5/sqrt(3)),repeat=3)))
    indices = (cells[:,None,:]+nodes).reshape(-1,3)
    xyz = (field['originMm']+field['stepMm']*(indices+field['offsets']))/1000
    x,y,z = xyz.T
    return np.column_stack((x,y*cos(angle)+z*sin(angle),z*cos(angle)-y*sin(angle)))


def moments(points):
    # Dot products of velocities under unit rotations about each axis
    # give all entries, including signed off-diagonal terms.
    vel = [np.cross(axis,points) for axis in np.eye(3)]
    return np.array([[np.mean(np.sum(v*w,axis=-1)) for w in vel] for v in vel])


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.models = {(r['profile'],r['kg']):r['model']
                      for r in study.read('project/posture-path.json')['cases']}
        cls.old = {}
        cls.full = {}
        for name in ('short-stock','stock-motion'):
            archive = study.read('project/nine-'+name+'.json')
            for row in archive['rows']:
                cls.old[row['kg'],row['dt']] = row
                prior, = [v for v in archive['control'] if v['dt']==row['dt']]
                cls.full[row['kg'],row['dt']] = prior['body']
        cls.motion = {(r['kg'],r['dt']):r['trial']['body']
                      for r in study.read('project/nine-region-motion.json')['rows']}
        cls.static = {}
        cls.points = {}
        for count,source,mass in ((881,'region','region-mass'),(725,'region-trim','trim-mass')):
            field = study.read('project/nine-'+source+'.json')
            for shape,kg in (('short',60),('tall',120)):
                cls.points[count,kg] = sample_cubes(field,cls.models[shape,kg]['flat'])
            for r in study.read('project/nine-'+mass+'.json')['rows']:
                if r['addedKg']==.93:
                    cls.static[count,r['kg'],r['dt']] = r

    def test_inputs_and_grid(self):
        pins = self.data['sources']
        self.assertEqual(pins,study.sources())
        self.assertEqual(self.data,study.report())
        for name in ('upperTensor','dynamics','physicalFit'):
            self.assertIsNone(self.data[name])
        root = Path(__file__).resolve().parents[1]
        for item,digest in pins.items():
            self.assertEqual(digest,sha256((root/item).read_bytes()).hexdigest(),item)
        self.assertCountEqual([(r['cellsPerSide'],r['kg'],r['dt']) for r in self.data['rows']],
                              product((881,725),(60,120),(.00025,.0005)))

    def test_mass_projection_and_signed_inertia(self):
        for r in self.data['rows']:
            count,kg,dt = r['cellsPerSide'],r['kg'],r['dt']
            ref = self.static[count,kg,dt]
            model = self.models[ref['shape'],kg]
            run = self.old[kg,dt]
            body = run['body']
            mass = body['lowerKg']
            stored = (10-2*run['reading']['paidMm']/1000)*.082
            self.assertEqual(r['addedKg'],.93)
            self.assertAlmostEqual(r['storedKg'],stored,places=11)
            self.assertAlmostEqual(r['lowerKg'],mass+.93,places=11)
            self.assertEqual(run['rawHash'],ref['rawHash'])
            old = -np.array(body['lowerCentre'])
            pre = -np.array([0.,*model['lower']])
            points = self.points[count,kg]
            self.assertEqual(len(points),16*count)
            new = (mass*old-stored*pre+(stored+.93)*points.mean(axis=0))/(mass+.93)
            np.testing.assert_allclose(r['lowerLocalM'],new,rtol=0,atol=1e-11)
            # Shift the original tensor to the final centroid once. Both
            # the removed point and the added volume now use this same axis.
            tensor = np.diag(body['lowerInertia'])+mass*moments(old-new)
            tensor -= stored*moments(pre-new)
            tensor += (stored+.93)*moments(points-new)
            np.testing.assert_allclose(r['localKgM2'],tensor,rtol=0,atol=1e-10)
            self.assertAlmostEqual(tensor[0,0],ref['pitchKgM2'],places=10)
            self.assertAlmostEqual(tensor[0,1],0.,places=11)
            self.assertAlmostEqual(tensor[0,2],0.,places=11)
            self.assertIsNone(r['measuredTensor'])

    def test_direct_transfer_from_fifty_metres(self):
        for r in self.data['rows']:
            count,kg,dt = r['cellsPerSide'],r['kg'],r['dt']
            full = self.full[kg,dt]
            before = -np.array(full['lowerCentre'])
            model = self.models[r['shape'],kg]
            point = -np.array([0.,*model['lower']])
            nodes = self.points[count,kg]
            # Remove the discarded and relocated portions in one operation.
            removed = (50-10)*.082+r['storedKg']
            placed = r['storedKg']+r['addedKg']
            mass = full['lowerKg']
            new = (mass*before-removed*point+placed*nodes.mean(axis=0))/(mass-removed+placed)
            np.testing.assert_allclose(new,r['lowerLocalM'],rtol=0,atol=1e-11)
            direct = np.diag(full['lowerInertia'])+mass*moments(before-new)
            direct += placed*moments(nodes-new)-removed*moments(point-new)
            np.testing.assert_allclose(direct,r['from50KgM2'],rtol=0,atol=1e-10)
            # Re-centering after removing a point adds a signed product term.
            # The two starting assumptions differ only in the yz block.
            dy,dz = (point-before)[1:]
            yz = 3.28*mass/(mass-3.28)*dy*dz
            self.assertAlmostEqual(yz,r['priorYzKgM2'],places=11)
            difference = [[0,0,0],[0,0,yz],[0,yz,0]]
            np.testing.assert_allclose(direct-r['localKgM2'],difference,rtol=0,atol=1e-10)
            mid = (direct[1,1]+direct[2,2])/2
            span = hypot((direct[1,1]-direct[2,2])/2,direct[1,2])
            np.testing.assert_allclose(sorted([direct[0,0],mid-span,mid+span]),
                                       r['from50PrincipalKgM2'],rtol=0,atol=1e-10)

    def test_principal_moments_and_original_pitch_run(self):
        for r in self.data['rows']:
            count,kg,dt = r['cellsPerSide'],r['kg'],r['dt']
            J = np.array(r['localKgM2'])
            np.testing.assert_allclose(J,J.T,rtol=0,atol=1e-12)
            # Reflection decouples the x axis. Solve the two remaining
            # eigenvalues directly instead of invoking a matrix eigensolver.
            centre = (J[1,1]+J[2,2])/2
            radius = hypot((J[1,1]-J[2,2])/2,J[1,2])
            values = sorted((J[0,0],centre-radius,centre+radius))
            np.testing.assert_allclose(r['principalKgM2'],values,rtol=0,atol=1e-10)
            self.assertGreater(values[0],0.)
            self.assertLessEqual(values[2],values[0]+values[1])
            # The prior pitch-only adapter kept transverse radii unchanged,
            # so the corresponding inertias scale with lower-segment mass.
            body = self.old[kg,dt]['body']
            scale = r['lowerKg']/body['lowerKg']
            native = [J[0,0],*(value*scale for value in body['lowerInertia'][1:])]
            np.testing.assert_allclose(r['nativeKgM2'],native,rtol=0,atol=1e-10)
            np.testing.assert_allclose(r['changeKgM2'],J-np.diag(native),rtol=0,atol=1e-10)
            if count==881:
                trial = self.motion[kg,dt]
                np.testing.assert_allclose(native,trial['lowerInertia'],rtol=0,atol=1e-10)
                np.testing.assert_allclose(r['lowerLocalM'],-np.array(trial['lowerCentre']),
                                           rtol=0,atol=1e-11)


if __name__=='__main__':
    unittest.main()
