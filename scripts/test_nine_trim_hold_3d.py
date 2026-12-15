"""Rebuild the trimmed and original holds from their flat-frame mass records."""
from cmath import rect
from itertools import product
import unittest

import numpy as np

from scripts import nine_trim_hold_3d as study
from scripts.test_nine_flex_hold import joint_law, reconstruct
from scripts.test_nine_flex_tangent import velocity
from scripts.test_nine_hold_modes import pose


def modal_forms(f, body, case, law, tensor):
    """Differentiate world positions and local-frame angular motion."""
    q, bias = np.array(case['q']), case['momentKgMm']
    R = pose(f, body, bias, q)[1]
    h = 4e-6
    def column(e):
        a, A = pose(f, body, bias, q+e)
        b, B = pose(f, body, bias, q-e)
        v = (a-b)/(2*h)
        spin = R.transpose(0, 2, 1)@((A-B)/(2*h))
        skew = (spin-spin.transpose(0, 2, 1))/2
        w = skew[:, [2, 0, 1], [1, 2, 0]]
        return np.vstack((v, w))
    low, up, wl, wu = np.stack([column(e) for e in h*np.eye(9)], axis=-1)
    common = (body['lowerKg']*(low.T@low) + body['upperKg']*(up.T@up)
              + wl.T@tensor['lowerKgM2']@wl)

    # At a root the residual term multiplying the derivative of the
    # velocity map vanishes. Use a separate stencil and quaternion forces.
    def residual(x):
        return reconstruct(f, body, law, bias, x)['residual']
    V = np.column_stack([velocity(f, q, d) for d in np.eye(9)])
    K = V.T@np.column_stack([(residual(q-e)-residual(q+e))/(2*h) for e in h*np.eye(9)])
    return (K+K.T)/2, common, wu


class TrimHold3D(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.law = joint_law()
        def index(path):
            return {(r['kg'], r['dt']): r for r in study.read('project/nine-'+path+'.json')['rows']}
        cls.motion = index('region-motion')
        cls.trim = index('trim-mass')
        cls.old = index('flex-hold')
        cls.flat = {(r['kg'], r['profile']): r['model']['flat']
                    for r in study.read('project/posture-path.json')['cases']}

    def body(self, row):
        key = row['kg'], row['dt']
        old = self.motion[key]
        source = old['frozen'] if row['cellsPerSide']==881 else self.trim[key]
        b = old['trial']['body']
        self.assertAlmostEqual(source['lowerKg'], b['lowerKg'])
        self.assertAlmostEqual(source['totalKg'], row['frozen']['totalKg'])
        # Mass records use the flat pose and point from joint to centre.
        # The quaternion kernel takes the opposite vector in segment axes.
        flat = self.flat[row['kg'], row['shape']]
        local = complex(*source['lowerMm'])*rect(.001, -flat)
        com_to_joint = [0., -local.real, -local.imag]
        if row['cellsPerSide']==881:
            np.testing.assert_allclose(com_to_joint, b['lowerCentre'], atol=1e-12, rtol=0)
        return dict(b, lowerCentre=com_to_joint)

    def test_sources(self):
        self.assertEqual(self.data['sources'], study.sources())
        for key in ('movingComparison', 'physicalFit', 'stability'):
            self.assertIsNone(self.data[key])

    def test_pairing(self):
        self.assertCountEqual([(r['kg'], r['dt'], r['cellsPerSide']) for r in self.rows],
                              product((60, 120), (.00025, .0005), (725, 881)))
        for row in self.rows:
            key = row['kg'], row['dt']
            f = row['frozen']
            self.assertEqual(row['shape'], self.old[key]['shape'])
            for k in ('eyes', 'tips', 'anchors', 'wallZ', 'paidM', 'lineK', 'totalKg',
                      'joint', 'upperArm', 'lowerRad', 'jointDeltaRad'):
                self.assertEqual(f[k], self.old[key]['frozen'][k])
            b = self.body(row)
            lower_arm = complex(*b['lowerCentre'][1:])*rect(1., f['lowerRad'])
            lower = np.array([0., -lower_arm.real, -lower_arm.imag])
            com = f['joint']+(lower*b['lowerKg']+np.array(f['upperArm'])*b['upperKg'])/b['totalKg']
            np.testing.assert_allclose(com, f['com'], atol=1e-11, rtol=0)

    def test_controls(self):
        parity = [-1, 1, 1, 1, -1, -1, 1, -1, -1]
        boxes = study.read('project/nine-bias-bounds.json')['boxes']
        moment = sum(b['kg']*b['xMm'] for b in boxes)
        span = sum(b['kg']*b['halfMm'] for b in boxes if b['key'] in ('controller','other'))
        for row in self.rows:
            self.assertEqual([c['case'] for c in row['cases']],
                             ['centred', 'nominal', 'reflected', 'minimum', 'maximum', 'cancelled'])
            np.testing.assert_allclose([c['momentKgMm'] for c in row['cases']],
                                       [0., moment, -moment, moment-span, moment+span, 0.],
                                       atol=1e-10, rtol=0)
            centered, positive, negative = row['cases'][:3]
            np.testing.assert_allclose(centered['q'], row['cases'][-1]['q'], atol=1e-10, rtol=0)
            for a, b in ((centered, centered), (positive, negative)):
                np.testing.assert_allclose(np.array(a['q'])*parity, b['q'], atol=1e-9, rtol=0)
            if row['cellsPerSide']==881:
                old = self.old[row['kg'], row['dt']]
                for a, b in zip(row['cases'][:3], old['cases'], strict=True):
                    self.assertEqual(a['ok'], b['ok'])
                    self.assertAlmostEqual(a['momentKgMm'], b['momentKgMm'])
                    np.testing.assert_allclose(a['q'], b['q'], atol=1e-10, rtol=0)

    def test_free_segment_balance(self):
        for row in self.rows:
            f = row['frozen']
            body = self.body(row)
            for c in row['cases']:
                with self.subTest(kg=row['kg'], dt=row['dt'], cells=row['cellsPerSide'], case=c['case']):
                    self.assertTrue(c['ok'], c['stop'])
                    self.assertTrue(c['segments']['ok'])
                    self.assertEqual(c['rank'], 9)
                    inferred = reconstruct(f, body, self.law, c['momentKgMm'], np.array(c['q']))
                    for field, actual in inferred.items():
                        np.testing.assert_allclose(c[field], actual, atol=1e-8, rtol=0, err_msg=field)
                    self.assertLess(max(abs(inferred['residual'])), 1e-7)
                    self.assertGreater(min(inferred['wallN']), 0.)
                    self.assertLess(max(inferred['wallN']), f['wallCap'])
                    self.assertTrue(np.all(np.abs(inferred['jointVectorRad']) < self.law.joint_limit_local_rad))
                    self.assertLess(c['wallCentre']['usage'], 1.)
                    self.assertGreater(min(c['pullsN']), 0.)

    def test_reported_changes(self):
        controls = {(r['kg'], r['dt']): r for r in self.rows if r['cellsPerSide']==881}
        for r in self.rows:
            base = controls[r['kg'], r['dt']]
            for trial, ref in zip(r['cases'], base['cases'], strict=True):
                self.assertEqual(trial['case'], ref['case'])
                change = trial['changeFrom881']
                delta = np.subtract(trial['q'], ref['q'])
                np.testing.assert_allclose(change['shiftMm'], 1000*delta[:3], atol=1e-10)
                np.testing.assert_allclose(change['anglesRad'], delta[3:], atol=1e-12)
                for field in ('wallN', 'pullsN'):
                    np.testing.assert_allclose(change[field], np.subtract(trial[field], ref[field]), atol=1e-9)

    def test_modal_frequencies(self):
        tensors = {(r['kg'], r['dt'], r['cellsPerSide'], r['case']): r
                   for r in study.read('project/nine-upper-tensor.json')['rows']}
        for row in self.rows:
            body = self.body(row)
            for c in row['cases']:
                tensor = tensors[row['kg'], row['dt'], row['cellsPerSide'], c['case']]
                K, common, wu = modal_forms(row['frozen'], body, c, self.law, tensor)
                alternatives = {'hz': tensor['upperKgM2'],
                                'zeroYzHz': tensor['upperZeroYzKgM2'],
                                'nativeUpperHz': np.diag(body['upperInertia'])}
                modes = c['modes']
                self.assertLess(modes['maxResidual'], 1e-6)
                self.assertLess(modes['maxStencilChangeHz'], 1e-6)
                self.assertAlmostEqual(np.linalg.eigvalsh(K)[0], modes['minimumCurvature'], delta=.001)
                for name, upper in alternatives.items():
                    M = common + wu.T@upper@wu
                    self.assertGreater(np.linalg.eigvalsh(M)[0], 0.)
                    values = np.linalg.eigvals(np.linalg.solve(M, K))
                    self.assertTrue(np.isreal(values).all() and min(values.real)>0)
                    hz = np.sqrt(np.sort(values.real))/(2*np.pi)
                    np.testing.assert_allclose(hz, modes[name], atol=1e-6, rtol=0, err_msg=name)
            pos, neg = row['cases'][1:3]
            np.testing.assert_allclose(pos['modes']['hz'], neg['modes']['hz'], atol=1e-6, rtol=0)


if __name__ == '__main__':
    unittest.main()
