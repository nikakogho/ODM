"""Check the short 60 kg model's mass change about the fixed body joint."""
from copy import deepcopy
from dataclasses import replace
import unittest

from scripts import nine_inertia as inertia


class MotionMass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pack = inertia.pack
        cls.cfg, cls.base, _, _ = pack.load.study.transfer(60, 'short')
        cls.brake = pack.load.brake_position('short')
        cls.control = pack.load.with_mass(cls.base, cls.brake, 0.)
        heavier = pack.load.with_mass(cls.base, cls.brake, 8.56 - 7.)
        cls.changed = pack.with_pack(heavier, pack.pack_position('short'), pack.pack_mass())

    def test_unchanged_control(self):
        old = deepcopy(self.cfg)
        control = inertia.adjust(self.cfg, self.base, self.control)
        self.assertEqual(control, old)
        self.assertEqual(control['equipment']['mass_kg'], 30.)
        control['body']['upper_radius_gyration_m'][0] += .01
        self.assertEqual(self.cfg, old)
        with self.assertRaises(ValueError):
            inertia.adjust(self.cfg, self.base, replace(self.control, upper=(.2, 0.)))

    def test_first_and_second_moments_at_joint(self):
        # Flat layout in metres including the short drawing's 155 mm rear offset.
        # Use two separate brake increments, and subtract the old pack explicitly.
        power = (0., .1992, -.19056)
        points = [(.78, (-.0765, .3534, -.18245)), (.78, (.0765, .3534, -.18245)),
                  (-2.5, power), (3.2 * .45359237, power)]
        old = deepcopy(self.cfg)
        new = inertia.adjust(self.cfg, self.base, self.changed)
        self.assertEqual(self.cfg, old)
        self.assertEqual(new['person'], old['person'])
        self.assertEqual(new['equipment']['mass_kg'], self.changed.gearKg)
        self.assertAlmostEqual(self.changed.gearKg, 30.511495584, places=12)
        self.assertAlmostEqual(new['equipment']['mass_kg'] * new['equipment']['lower_fraction'],
                               30 * old['equipment']['lower_fraction'], places=12)
        before, after = old['body'], new['body']
        for field in ('lower_radius_gyration_m', 'lower_com_to_joint_local_m'):
            self.assertEqual(before[field], after[field])
        m0 = self.base.upperMass
        m1 = m0 + sum(dm for dm, _ in points)
        self.assertAlmostEqual(m1, self.changed.upperMass, places=12)
        c0, c1 = [b['joint_to_upper_com_local_m'] for b in (before, after)]
        r0, r1 = [b['upper_radius_gyration_m'] for b in (before, after)]
        for axis, j, k in ((0, 1, 2), (1, 0, 2), (2, 0, 1)):
            with self.subTest(axis=axis):
                first = sum(dm * p[axis] for dm, p in points)
                self.assertAlmostEqual(m1*c1[axis] - m0*c0[axis], first, places=11)
                # Transfer both aggregate inertias back to the same joint.
                # For sagittal pitch only y and z contribute.
                initial = m0*(r0[axis]**2 + c0[j]**2 + c0[k]**2)
                final = m1*(r1[axis]**2 + c1[j]**2 + c1[k]**2)
                delta = sum(dm*(p[j]**2 + p[k]**2) for dm, p in points)
                self.assertAlmostEqual(final - initial, delta, places=11)

    def test_reject_other_mass_or_location(self):
        pack = inertia.pack
        other = pack.load.with_mass(self.base, self.brake, 8.46 - 7.)
        other = pack.with_pack(other, pack.pack_position('short'), pack.pack_mass())
        y, z = self.changed.upper
        for model in (other, replace(self.changed, upper=(y, z+.001))):
            with self.assertRaises(ValueError):
                inertia.adjust(self.cfg, self.base, model)
