"""Independent geometry and external wrench controls. No statics solver imports."""
import itertools
import json
import math
from pathlib import Path
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_bytes())


C = read('simulation/configs/contact-fixture-v1.json')
A, S = C['anchor_half_width_m'], C['eye_half_width_m']
G = C['gravity_m_s2']
SIGNS = np.array([-1., 1.])


def lines(eye_mid, lateral, anchor_y, width=A):
    anchors = np.array([0., anchor_y, C['anchor_z_m']]) + np.outer(SIGNS, [width, 0., 0.])
    eyes = eye_mid + S*np.outer(SIGNS, lateral)
    return anchors - eyes


class RotationControls(unittest.TestCase):
    def test_tilt_can_preserve_lengths_but_not_person_force_balance(self):
        theta = math.pi/6
        co, si = math.cos(theta), math.sin(theta)
        rotation = np.array([[co, -si, 0.], [si, co, 0.], [0., 0., 1.]])
        u = rotation[:, 0]
        height, z = C['anchor_y_m'], C['eye_z_m']
        # In XY the midpoint gap must be perpendicular to the vector
        # separating a support line from that gap. Scale it to retain length.
        side = np.array([A, 0.]) - S*u[:2]
        gap = np.array([-side[1], side[0]])
        gap *= math.sqrt((height**2+(A-S)**2)/(gap @ gap)-1)
        mid = np.array([-gap[0], height-gap[1], z])
        target = lines([0., 0., z], [1., 0., 0.], height)
        tilted = lines(mid, u, height)
        np.testing.assert_allclose(np.linalg.norm(tilted, axis=1),
                                   np.linalg.norm(target, axis=1), atol=1e-12, rtol=0)
        for sign, y in itertools.product(SIGNS, C['roller_rows_y_m']):
            point = rotation @ [sign*C['roller_half_width_m'], y, 0.]
            self.assertEqual(point[2], 0.)
        for name in ('upper', 'seat'):
            for sign in SIGNS:
                endpoints = [np.array(C[f'{name}_{body}_m']) + [sign*C['strap_half_width_m'], 0., 0.]
                             for body in ('equipment', 'person')]
                self.assertAlmostEqual(u @ (rotation @ (endpoints[0]-endpoints[1])), 0.)
        self.assertAlmostEqual(u @ rotation[:, 2], 0.)  # back normal
        self.assertAlmostEqual(u @ [0., -G, 0.], -G/2)

    def test_length_difference_at_arbitrary_heights_and_flips(self):
        for sigma, zsign, t, y in itertools.product(SIGNS, SIGNS, [-.25, 0., .4], [-2., 0., 2.]):
            R = np.diag([sigma, sigma*zsign, zsign])
            self.assertAlmostEqual(np.linalg.det(R), 1.)
            vectors = lines([t, y, zsign*C['eye_z_m']], R[:, 0], C['anchor_y_m'])
            left, right = np.sum(vectors**2, axis=1)
            self.assertAlmostEqual(right-left, -4*(A-sigma*S)*t)
            self.assertEqual(math.isclose(left, right), t == 0.)

    def test_equal_half_widths_remove_the_lateral_force_condition(self):
        vectors = lines([0., 0., C['eye_z_m']], [1., 0., 0.], C['anchor_y_m'], width=S)
        np.testing.assert_array_equal(vectors[:, 0], [0., 0.])
        # Unequal forces can now supply a moment about Z without a lateral resultant.
        forces = vectors * np.array([[1.], [2.]])
        self.assertEqual(forces[:, 0].sum(), 0.)
        self.assertNotEqual(SIGNS @ forces[:, 1], 0.)

    def test_external_moment_contradiction_over_frozen_grid(self):
        poses = read('work/contact-mass-v1/summary.json')['poses']
        layouts = read('work/contact-centre-v1/summary.json')['by_mass']
        offsets = read('work/contact-lateral-v1/protocol.json')['offsets_mm']
        self.assertGreater(A, S)
        self.assertGreater(C['roller_half_width_m'], 0.)
        self.assertEqual(C['equipment_com_m'][0], 0.)
        self.assertEqual(C['person_com_m'][0], 0.)
        checked = 0
        for layout, pose in itertools.product(layouts, poses):
            p, e = pose['surrogate_kg'], layout['equipment_kg']
            height = pose['height_m']
            ref = lines([0., pose['rise_m'], C['eye_z_m']], [1., 0., 0.], height)
            length2 = ref[0] @ ref[0]
            for sigma, zsign in itertools.product(SIGNS, repeat=2):
                z = zsign*C['eye_z_m']
                gap2 = length2-(A-sigma*S)**2-(C['anchor_z_m']-z)**2
                if gap2 <= 0:
                    continue  # No real gap or no upward force available.
                mid = np.array([0., height-math.sqrt(gap2), z])
                u = np.array([sigma, 0., 0.])
                support = lines(mid, u, height)
                # Solve X,Y forces directly. A nonpositive vertical gap has
                # already been excluded by positive weight and taut tensions.
                forces = support * np.linalg.solve(support[:, :2].T, [0., (p+e)*G])[:, None]
                torque = np.cross(S*np.outer(SIGNS, u), forces).sum(axis=0)[2]
                self.assertAlmostEqual(torque, 0., places=9)
                for offset in offsets:
                    gravity = np.cross(u*offset/1000, [0., -p*G, 0.])
                    self.assertEqual(abs(torque+gravity[2]) < C['residual_tolerance'], offset == 0)
                    if offset and sigma == zsign == 1:
                        checked += 1
        self.assertEqual(checked, 1728)


if __name__ == '__main__':
    unittest.main()
