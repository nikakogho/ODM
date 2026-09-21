import unittest
import numpy as np
from scripts import mass_properties as m


class Tests(unittest.TestCase):
    def point(self, mass, center):
        return m.Component(mass, center, np.zeros((3, 3)))

    def test_uniform_box_oracle(self):
        np.testing.assert_allclose(m.box_inertia(40., (.6, .6, .3)), np.diag((1.5, 1.5, 2.4)), atol=1e-14)

    def test_two_point_masses_parallel_axis(self):
        result = m.combine((self.point(2., (-1., 0., 0.)), self.point(2., (1., 0., 0.))))
        self.assertEqual(result.mass_kg, 4.)
        np.testing.assert_array_equal(result.center_m, (0., 0., 0.))
        np.testing.assert_array_equal(result.inertia_kg_m2, np.diag((0., 4., 4.)))

    def test_unequal_mass_com_and_shift(self):
        a = m.combine((self.point(1., (0., 0., 0.)), self.point(3., (4., 0., 0.))))
        b = m.combine((self.point(1., (10., -4., 6.)), self.point(3., (14., -4., 6.))))
        np.testing.assert_array_equal(a.center_m, (3., 0., 0.))
        np.testing.assert_array_equal(a.inertia_kg_m2, np.diag((0., 12., 12.)))
        np.testing.assert_array_equal(np.array(b.center_m)-a.center_m, (10., -4., 6.))
        np.testing.assert_array_equal(a.inertia_kg_m2, b.inertia_kg_m2)

    def test_rotation_covariance_and_products_of_inertia(self):
        angle = .43
        r = np.array(((np.cos(angle), -np.sin(angle), 0.), (np.sin(angle), np.cos(angle), 0.), (0., 0., 1.)))
        j = m.box_inertia(3., (.2, .4, .6))
        components = (m.Component(3., (1., 2., 0.), j), self.point(2., (-1., 0., 1.)))
        result = m.combine(components)
        rotated = m.combine(tuple(m.Component(x.mass_kg, r@x.center_m, x.inertia_kg_m2, r) for x in components))
        np.testing.assert_allclose(rotated.center_m, r@result.center_m, atol=1e-14)
        np.testing.assert_allclose(rotated.inertia_kg_m2, r@result.inertia_kg_m2@r.T, atol=1e-13)
        self.assertGreater(abs(rotated.inertia_kg_m2[0][1]), .1)

    def test_physical_tensor_rejections_and_degenerate_limits(self):
        for bad in (np.diag((-1., 1., 1.)), np.diag((1., 1., 3.)), ((1., .1, 0.), (0., 1., 0.), (0., 0., 1.))):
            with self.assertRaises(ValueError): m.inertia_tensor(bad)
        m.inertia_tensor(np.diag((0., 1., 1.)))
        m.inertia_tensor(np.zeros((3, 3)))

    def test_invalid_numeric_inputs(self):
        for mass in (0., -1., True, float('nan'), float('inf'), '2', 1+0j):
            with self.subTest(mass=mass), self.assertRaises(ValueError): self.point(mass, (0., 0., 0.))
        for center in ((True, 0., 0.), ('1', 0., 0.), (float('nan'), 0., 0.), (1+0j, 0., 0.), (0., 0.)):
            with self.assertRaises(ValueError): self.point(1., center)
        for dimensions in ((0., 1., 1.), (-1., 1., 1.), (True, 1., 1.)):
            with self.assertRaises(ValueError): m.box_inertia(1., dimensions)

    def test_rotation_reflection_and_scale_rejected(self):
        for r in (np.diag((-1., 1., 1.)), np.diag((1., 1., 2.))):
            with self.assertRaises(ValueError): m.Component(1., (0., 0., 0.), np.eye(3), r)

    def test_current_assumed_inertia_fails_illustrative_envelope(self):
        result = m.box_screen(m.Component(40., (0., 0., 0.), np.diag((10., 15., 10.))), (.6, .6, .3))
        self.assertFalse(result['necessary_bounds_pass'])
        self.assertEqual(result['inertia_axis_pass'], [False]*3)
        np.testing.assert_allclose(result['inertia_bounds_kg_m2'], (4.5, 4.5, 7.2))

    def test_uniform_box_pass_and_outside_com_refusal(self):
        body = m.Component(40., (0., 0., 0.), m.box_inertia(40., (.6, .6, .3)))
        self.assertTrue(m.box_screen(body, (.6, .6, .3))['necessary_bounds_pass'])
        self.assertFalse(m.box_screen(self.point(1., (1., 0., 0.)), (1., 1., 1.))['center_inside'])
        self.assertTrue(m.box_screen(self.point(1., (1., 0., 0.)), (1., 1., 1.), (1., 0., 0.))['necessary_bounds_pass'])

    def test_envelope_rotation_is_respected(self):
        body = m.Component(1., (0., 0., 0.), m.box_inertia(1., (3., .1, .1)))
        self.assertTrue(m.box_screen(body, (3., .1, .1))['necessary_bounds_pass'])
        r = ((0., -1., 0.), (1., 0., 0.), (0., 0., 1.))
        turned = m.Component(body.mass_kg, body.center_m, body.inertia_kg_m2, r)
        self.assertFalse(m.box_screen(turned, (3., .1, .1))['necessary_bounds_pass'])

    def test_second_moment_bounds_are_stronger_than_pair_sums(self):
        # Mass concentrated along z cannot fit a thin-z box even when all
        # inertia pair-sum bounds alone pass.
        body = m.Component(1., (0., 0., 0.), np.diag((.5, .5, 0.)))
        result = m.box_screen(body, (2., 2., .2))
        self.assertTrue(all(result['inertia_axis_pass']))
        self.assertFalse(result['necessary_bounds_pass'])

    def test_inventory_and_screen_type_checks(self):
        for entries in ((), ({'mass_kg': 1.},)):
            with self.assertRaises(ValueError): m.combine(entries)
        with self.assertRaises(ValueError): m.box_screen({}, (1., 1., 1.))

    def test_seeded_point_cloud_oracle_and_grouping(self):
        rng = np.random.default_rng(30301)
        for _ in range(100):
            points = rng.normal(size=(12, 3)); weights = rng.uniform(.1, 10., 12)
            parts = tuple(self.point(w, p) for w, p in zip(weights, points))
            result = m.combine(parts)
            center = np.average(points, axis=0, weights=weights)
            delta = points-center
            # Independent second-moment expression; no parallel_axis call.
            second = (delta.T*weights)@delta
            expected = np.trace(second)*np.eye(3)-second
            np.testing.assert_allclose(result.center_m, center, atol=1e-13)
            np.testing.assert_allclose(result.inertia_kg_m2, expected, atol=1e-11)
            grouped = m.combine((m.combine(parts[:5]), m.combine(parts[5:])))
            np.testing.assert_allclose(grouped.inertia_kg_m2, expected, atol=1e-11)
            np.testing.assert_allclose(grouped.center_m, center, atol=1e-13)

    def test_random_mass_inside_envelope_never_fails_necessary_bounds(self):
        rng = np.random.default_rng(30302)
        for _ in range(100):
            dimensions = rng.uniform(.05, 2., 3)
            points = rng.uniform(-.5, .5, (20, 3))*dimensions
            result = m.combine(tuple(self.point(w, p) for w, p in zip(rng.uniform(.1, 10., 20), points)))
            self.assertTrue(m.box_screen(result, dimensions)['necessary_bounds_pass'])

    def test_large_finite_tensor_does_not_overflow_validation(self):
        np.testing.assert_array_equal(m.inertia_tensor(np.eye(3)*1e308), np.eye(3)*1e308)
        with np.errstate(over='ignore', invalid='ignore'):
            with self.assertRaises(ValueError): m.parallel_axis(1e308, (1e308, 0., 0.))

    def test_unrepresentable_integers_refused_cleanly(self):
        huge = 10**1000
        with self.assertRaises(ValueError): m.positive_mass(huge)
        with self.assertRaises(ValueError): self.point(1., (huge, 0., 0.))


if __name__ == '__main__': unittest.main()
