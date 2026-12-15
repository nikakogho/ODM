"""Challenge the static derivative and contact checks with deliberately stale inputs."""
from copy import deepcopy
from dataclasses import replace
import unittest

from scripts import nine_load as load, nine_load_check as verify


class LoadCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg, cls.base, cls.tips, _ = load.study.transfer(120, 'short')
        cls.reference = verify.original()
        cls.position = load.brake_position('short')

    def checker(self, model):
        return verify.make_checker(self.reference, self.cfg, model, self.tips, 'short')

    def test_rebuild(self):
        before = deepcopy(self.cfg)
        original_tips = verify.p.read_tips
        for extra in (0., 1.46, 1.56):
            m = load.with_mass(self.base, self.position, extra)
            self.assertEqual(m.kg, 120)
            self.assertAlmostEqual(m.weight / m.gravity, 150 + extra)
            self.assertAlmostEqual(m.upperMass, self.base.upperMass + extra)
            for i in (0, 1):
                self.assertAlmostEqual(m.upperMass * m.upper[i],
                    self.base.upperMass * self.base.upper[i] + extra * self.position[i])
            check = self.checker(m)
            for f in (0., .25, 1.):
                q = m.balance(f, span=.08)
                linear, angular, torque, utilization = check(q, f)
                self.assertLess(max(linear, angular), 1e-6)
                self.assertAlmostEqual(torque, abs(q['upper'] - q['lower']) * m.spring)
                self.assertTrue(0 <= utilization <= 1)
        self.assertEqual(before, self.cfg)
        self.assertIs(original_tips, verify.p.read_tips)

    def test_reject_stale_mass_and_contact(self):
        m = load.with_mass(self.base, self.position, 1.46)
        with self.assertRaisesRegex(ValueError, 'upper segment'):
            self.checker(replace(m, upperMass=self.base.upperMass))
        check = self.checker(m)
        q = m.balance(.25, span=.08)
        with self.assertRaisesRegex(ValueError, 'vertical load split'):
            check(dict(q, ground=q['ground'] + 1), .25)
        # At full line support the ground force vanishes. A stale control pose
        # still fails the derivative, and only the sole test sees a false pivot.
        with self.assertRaisesRegex(ValueError, 'Unbalanced body'):
            check(self.base.balance(1., span=.08), 1.)
        q = m.balance(1., span=.08)
        with self.assertRaisesRegex(ValueError, 'Contact outside foot'):
            check(dict(q, contact=q['contact'] + 1), 1.)
