"""Verify frozen vibration modes by differentiating positions and orientations."""
from itertools import combinations, product
from math import pi
import unittest

import numpy as np

from scripts import nine_hold_modes as study
from simulation.src.odm_sim import stage08a_multibody_3d as body3d


def pose(f,body,bias,q):
    """World centres and orientations of the two segments at fixed payout."""
    ex,ey,ez = np.eye(3)
    axis,mul = body3d.quat_from_axis_angle,body3d.quat_mul
    base = mul(axis(ez,q[5]),mul(axis(ey,q[4]),axis(ex,q[3])))
    lower = mul(base,axis(ex,f['lowerRad']))
    rotation = q[6:]+ex*f['jointDeltaRad']
    upper = mul(lower,axis(rotation,np.linalg.norm(rotation)))
    joint = q[:3]+body3d.rotate(base,f['joint'])
    local = np.array(body['upperCentre'])+ex*bias/(1000*body['upperKg'])
    positions = np.array([joint-body3d.rotate(lower,body['lowerCentre']),
                          joint+body3d.rotate(upper,local)])
    return positions,np.array([body3d.quat_matrix(lower),body3d.quat_matrix(upper)])


def energy_matrices(f,case,body,tensors):
    q,bias = np.array(case['q']),case['momentKgMm']
    _,R = pose(f,body,bias,q)

    def energy(rate):
        h = 5e-6
        p1,R1 = pose(f,body,bias,q+h*rate)
        p0,R0 = pose(f,body,bias,q-h*rate)
        v = (p1-p0)/(2*h)
        # R^T dR is the angular velocity in each segment's local axes.
        spin = R.transpose(0,2,1)@((R1-R0)/(2*h))
        skew = (spin-spin.transpose(0,2,1))/2
        low,up = skew[:,[2,0,1],[1,2,0]]
        translate = body['lowerKg']*(v[0]@v[0])+body['upperKg']*(v[1]@v[1])
        return .5*(translate+np.dot(body['upperInertia'],up**2)+low@tensors@low)

    # The kinetic energy Hessian gives all three mass matrices, including
    # coupling between rotations about the joint and motion of the eyes.
    matrices = np.empty((len(tensors),9,9))
    basis = np.eye(9)
    for i in range(9):
        matrices[:,i,i] = 2*energy(basis[i])
    for i,j in combinations(range(9),2):
        cross = (energy(basis[i]+basis[j])-energy(basis[i]-basis[j]))/2
        matrices[:,i,j] = matrices[:,j,i] = cross
    return matrices


def index(name):
    return {(r['kg'],r['dt']):r for r in study.read('project/nine-'+name+'.json')['rows']
            if r.get('cellsPerSide',881)==881}


class HoldModes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.flex = index('flex-hold')
        cls.tangent = index('flex-tangent')
        cls.archive = index('region-motion')
        cls.tensor = index('region-tensor')

    def test_grid_and_sources(self):
        self.assertEqual(self.data['sources'],study.sources())
        for key in ('stability','dynamicBalance','physicalFit'):
            self.assertIsNone(self.data[key])
        self.assertEqual(study.frequencies([-1.,0.,(2*pi)**2]),[None,None,1.])
        self.assertCountEqual([(r['kg'],r['dt']) for r in self.rows],product((60,120),(.00025,.0005)))
        for r in self.rows:
            key = r['kg'],r['dt']
            self.assertEqual(r['shape'],self.flex[key]['shape'])
            self.assertEqual(self.tensor[key]['cellsPerSide'],881)
            np.testing.assert_allclose([c['momentKgMm'] for c in r['cases']],[0.,65.8,-65.8])

    def test_kinetic_energy_and_frequencies(self):
        for r in self.rows:
            key = r['kg'],r['dt']
            root,record = self.flex[key],self.tensor[key]
            body = self.archive[key]['trial']['body']
            tensors = np.array([np.diag(body['lowerInertia']),record['localKgM2'],record['from50KgM2']])
            for c,case,probe in zip(r['cases'],root['cases'],self.tangent[key]['cases'],strict=True):
                self.assertEqual(c['momentKgMm'],case['momentKgMm'])
                self.assertEqual(c['momentKgMm'],probe['momentKgMm'])
                self.assertTrue(case['ok'])
                matrices = energy_matrices(root['frozen'],case,body,tensors)
                tangent = np.array(min(probe['checks'],key=lambda x:x['h'])['tangent'])
                K = (tangent+tangent.T)/2
                for label,expected,tensor in zip(('hz','localTensorHz','from50TensorHz'),
                                                matrices,tensors,strict=True):
                    with self.subTest(kg=r['kg'],dt=r['dt'],bias=c['momentKgMm'],tensor=label):
                        actual = study.mass(root['frozen'],case,body,tensor)
                        np.testing.assert_allclose(actual,expected,rtol=1e-8,atol=1e-8)
                        self.assertGreater(min(np.linalg.eigvalsh(expected)),0.)
                        # Direct eigenvalues of M^-1 K give an independent
                        # route to the generalised symmetric spectrum.
                        values = np.linalg.eigvals(np.linalg.solve(expected,K))
                        self.assertTrue(np.all(np.isreal(values)))
                        self.assertGreater(min(values.real),0.)
                        hz = np.sqrt(np.sort(values.real))/(2*pi)
                        np.testing.assert_allclose(c[label],hz,rtol=1e-8,atol=1e-9)
                M = np.asarray(c['mass'])
                np.testing.assert_allclose(M,matrices[0],atol=1e-8,rtol=1e-8)
                self.assertEqual(c['rank'],np.linalg.matrix_rank(M))
                np.testing.assert_allclose(np.linalg.eigvalsh(M),c['massEigenvalues'],atol=1e-9)
                self.assertAlmostEqual(c['condition'],np.linalg.cond(M),places=7)
                modes = np.asarray(c['modes'])
                lam = np.array(c['lambdaPerS2'])
                np.testing.assert_allclose(lam,(2*pi*np.asarray(c['hz']))**2,rtol=1e-10)
                np.testing.assert_allclose(modes.T@M@modes,np.eye(9),atol=1e-9)
                np.testing.assert_allclose(K@modes,(M@modes)*lam,rtol=1e-8,atol=1e-8)
                error = np.linalg.norm(K@modes-(M@modes)*lam,axis=0)
                np.testing.assert_allclose(error,c['residualNorm'],atol=1e-10)
                self.assertAlmostEqual(c['stepsPerFastest'],1/(r['dt']*max(c['hz'])))
                self.assertAlmostEqual(c['maxOmegaDt'],2*pi/c['stepsPerFastest'])
                delta = max(abs(x-y) for label in ('localTensorHz','from50TensorHz')
                            for x,y in zip(c[label],c['hz'],strict=True))
                self.assertAlmostEqual(c['maxChangeTensorHz'],delta,places=10)
                changes = []
                for check in probe['checks']:
                    raw = np.array(check['tangent'])
                    values = np.linalg.eigvals(np.linalg.solve(M,(raw+raw.T)/2))
                    frequencies = np.sqrt(np.sort(values.real))/(2*pi)
                    changes.append(max(abs(frequencies-c['hz'])))
                self.assertAlmostEqual(c['maxStencilChangeHz'],max(changes),delta=1e-9)

    def test_reflected_controls(self):
        parity = np.diag([-1,1,1,1,-1,-1,1,-1,-1])
        for r in self.rows:
            zero,pos,neg = r['cases']
            basis = np.array(zero['modes'])
            self.assertEqual(r['centeredParity'],[-1,1,-1,-1,1,-1,1,1,-1])
            np.testing.assert_allclose(parity@basis,basis*r['centeredParity'],rtol=0,atol=1e-7)
            for case in r['cases']:
                # Expanding in the centered mass-orthonormal basis turns
                # modal kinetic energy into a sum of squared coefficients.
                coefficients = np.linalg.solve(basis,case['modes'])
                shares = coefficients**2/np.sum(coefficients**2,axis=0)
                np.testing.assert_allclose(np.diag(shares),case['centeredOverlapSquared'],
                                           rtol=0,atol=1e-10)
            for left,right in ((zero,zero),(pos,neg)):
                M = np.array(left['mass'])
                np.testing.assert_allclose(parity@M@parity,right['mass'],rtol=0,atol=1e-8)
                for label in ('hz','localTensorHz','from50TensorHz'):
                    np.testing.assert_allclose(left[label],right[label],rtol=1e-7)
                # Individual signs are arbitrary for these distinct modes.
                paired = np.array(left['modes']).T@M@parity@right['modes']
                np.testing.assert_allclose(abs(paired),np.eye(9),rtol=0,atol=1e-6)


if __name__=='__main__':
    unittest.main()
