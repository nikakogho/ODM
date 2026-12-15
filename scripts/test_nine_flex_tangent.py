"""Independent world-frame virtual work and tangent checks at the flexed holds."""
import unittest

import numpy as np

from scripts import nine_flex_hold as hold
from scripts import nine_flex_tangent as tangent


def rotation(v):
    # Rodrigues exponential, including its zero-angle limit.
    x, y, z = v
    S = np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])
    a = np.linalg.norm(v)/np.pi
    return np.eye(3) + np.sinc(a)*S + .5*np.sinc(a/2)**2*(S@S)


def frames(f, q):
    p, y, r = q[3:6]
    lower = (rotation([0., 0., r]) @ rotation([0., y, 0.])
             @ rotation([p+f['lowerRad'], 0., 0.]))
    relative = rotation(q[6:]+[f['jointDeltaRad'], 0., 0.])
    return lower, lower@relative


def velocity(f, q, direction):
    step = 1e-5
    now = frames(f, q)
    plus, minus = frames(f, q+step*direction), frames(f, q-step*direction)
    world = []
    for R, a, b in zip(now, plus, minus, strict=True):
        spin = ((a-b)/(2*step))@R.T
        skew = (spin-spin.T)/2
        world.append(skew[[2, 0, 1], [1, 2, 0]])
    return np.r_[direction[:3], world[0], world[1]-world[0]]


def potential(f, bias, q, spring):
    lower, upper = frames(f, q)
    old_lower, old_upper = frames(f, np.zeros(9))
    undo = lower@old_lower.T
    # Point coordinates were stored in the original world orientation.
    spans = np.asarray(f['anchors']) - q[:3] - np.asarray(f['eyes'])@undo.T
    stretch = np.linalg.norm(spans, axis=1)-f['paidM']
    compression = np.asarray(f['tips'])@undo[2]+q[2]-f['wallZ']
    relative = q[6:]+[f['jointDeltaRad'], 0., 0.]
    arm = old_upper.T@f['upperArm']+[.001*bias/f['upperMass'], 0., 0.]
    remaining = np.array(f['com'])*f['totalKg']-np.array(f['upperArm'])*f['upperMass']
    gravity = f['gravity']*(q[1]*f['totalKg']+undo[1]@remaining+f['upperMass']*(upper[1]@arm))
    # The tested probes stay on the active, uncapped contact branches.
    return gravity+.5*(f['lineK']*(stretch@stretch) + f['wallK']*(compression@compression)
                         + np.dot(relative**2, spring))


class FlexTangent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = tangent.read(tangent.OUTPUT)
        cls.base = tangent.read(hold.OUTPUT)
        joint = tangent.read(hold.BODY)['ball_joint']
        cls.spring = joint['relative_rotation_stiffness_local']['value']

    def test_inputs(self):
        self.assertEqual(self.data['sources'], tangent.sources())
        self.assertEqual(self.base['sources'], hold.sources())
        self.assertEqual(len(self.data['rows']), 4)
        for name in ('dynamicBalance', 'stability', 'physicalFit'):
            self.assertIsNone(self.data[name])
        for old, row in zip(self.base['rows'], self.data['rows'], strict=True):
            self.assertTrue(old['controlsOk'])
            for key in ('kg', 'dt'):
                self.assertEqual(old[key], row[key])
            self.assertEqual([c['momentKgMm'] for c in old['cases']],
                             [c['momentKgMm'] for c in row['cases']])
            for c in row['cases']:
                self.assertEqual([item['h'] for item in c['checks']], self.data['steps'])

    def test_velocity_map(self):
        for row in self.base['rows']:
            f = row['frozen']
            poses = [np.array(c['q']) for c in row['cases']]
            # Non-collinear synthetic orientation and the removable singularity.
            poses.append(np.array([0., 0., 0., .15, -.08, .04, .06, .1, -.05]))
            neutral = np.zeros(9)
            neutral[6] = -f['jointDeltaRad']
            poses.append(neutral)
            for q in poses:
                oracle = np.column_stack([velocity(f, q, d) for d in np.eye(9)])
                np.testing.assert_allclose(tangent.work_matrix(f, q), oracle, rtol=0, atol=1e-9)

    def test_reject_changed_contact_regime(self):
        row = self.base['rows'][0]
        centered = row['cases'][0]
        q = np.array(centered['q'])
        f = row['frozen']
        slack = dict(f, paidM=max(centered['lengthsM'])+.01)
        clipped = dict(f, wallCap=min(centered['wallN'])/2)
        for change in (slack, clipped):
            with self.assertRaisesRegex(ValueError, 'regime'):
                tangent.sample(change, centered['momentKgMm'], q)

    def test_virtual_work(self):
        # Differentiate work in a direction mixing both rotations and all
        # translations. Each column uses the velocity map at the perturbed pose.
        d = np.array([.3, -.7, .2, 1., .8, -.4, .5, -.6, -.9])
        for old, row in zip(self.base['rows'], self.data['rows'], strict=True):
            f = old['frozen']
            for src, c in zip(old['cases'], row['cases'], strict=True):
                q = np.array(src['q'])
                def work(x):
                    wrench = hold.state(f, c['momentKgMm'], x)['residual']
                    return velocity(f, x, d)@wrench
                for check in c['checks']:
                    h = check['h']
                    oracle = [(work(q-e)-work(q+e))/(2*h) for e in h*np.eye(9)]
                    np.testing.assert_allclose(d@check['tangent'], oracle, rtol=2e-9, atol=1e-5)

    def test_reflections_and_spectrum(self):
        mirror = np.diag([-1., 1., 1., 1., -1., -1., 1., -1., -1.])
        for row in self.data['rows']:
            steps = [c['checks'] for c in row['cases']]
            self.assertGreaterEqual(len(set(c['h'] for c in steps[0])), 2)
            for center, plus, minus in zip(*steps, strict=True):
                for c in (center, plus, minus):
                    self.assertEqual(c['h'], center['h'])
                    K = np.array(c['tangent'])
                    self.assertEqual(K.shape, (9, 9))
                    skew = np.linalg.svd(K-K.T, compute_uv=False)[0]/2
                    self.assertAlmostEqual(skew, c['skewNorm'], delta=1e-10)
                    self.assertTrue(0 < skew < 1e-3)
                    eigs = np.linalg.eigvalsh((K+K.T)/2)
                    np.testing.assert_allclose(eigs, c['symmetricEigenvalues'], atol=1e-8, rtol=1e-10)
                    self.assertGreater(eigs[0], 0.)
                    free = np.arange(9) != 6
                    disp = np.eye(9)[6]
                    disp[free] = np.linalg.solve(K[np.ix_(free, free)], -K[free, 6])
                    response = K@disp
                    np.testing.assert_allclose(response[free], 0., atol=1e-8)
                    self.assertGreater(response[6], 0.)
                    self.assertAlmostEqual(response[6], c['relaxedJointXNmPerRad'], delta=1e-8)
                for a, b in ((center, center), (plus, minus)):
                    np.testing.assert_allclose(mirror@a['tangent']@mirror, b['tangent'],
                                               atol=1e-3, rtol=1e-7)

    def test_weakest_direction_energy(self):
        for old, row in zip(self.base['rows'], self.data['rows'], strict=True):
            for src, c in zip(old['cases'], row['cases'], strict=True):
                self.assertEqual(c['minimumSign'], 'positive')
                self.assertGreater(min(c['minMargins']), 0.)
                K = np.array(min(c['checks'], key=lambda v: v['h'])['tangent'])
                vals, vecs = np.linalg.eigh((K+K.T)/2)
                self.assertAlmostEqual(vals[0], c['finestMin'], delta=1e-8)
                direction = np.array(c['weakestDirection'])
                self.assertAlmostEqual(abs(direction@vecs[:, 0]), 1.)
                def energy(q):
                    return potential(old['frozen'], c['momentKgMm'], q, self.spring)
                def work(q):
                    residual = hold.state(old['frozen'], c['momentKgMm'], q)['residual']
                    return velocity(old['frozen'], q, direction)@residual
                q = np.array(src['q'])
                for check in c['energyCheck']:
                    d = direction*check['h']
                    curvature = (energy(q+d)-2*energy(q)+energy(q-d))/check['h']**2
                    self.assertAlmostEqual(curvature, check['curvature'], delta=.001)
                    self.assertAlmostEqual(curvature, vals[0], delta=.001)
                    for sign, key in [(1, 'restoringPlus'), (-1, 'restoringMinus')]:
                        restoring = sign*(work(q)-work(q+sign*d))/check['h']
                        self.assertGreater(restoring, 0.)
                        self.assertAlmostEqual(restoring, check[key], delta=1e-6)


if __name__ == '__main__':
    unittest.main()
