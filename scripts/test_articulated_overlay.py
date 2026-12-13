"""Offline coordinate, geometry and witness checks. No upstream or private files."""
import json
import math
import unittest

from scripts import articulated_overlay as overlay

V = overlay.V


def turn(axis, angle, point):
    # Rodrigues formula for an independent check of the quaternion chain.
    u = V.scale(axis, 1/math.hypot(*axis))
    c, s = math.cos(angle), math.sin(angle)
    return V.add(V.scale(point, c),
                 V.add(V.scale(V.cross(u, point), s), V.scale(u, V.dot(u, point)*(1-c))))


class Controls(unittest.TestCase):
    def test_pivot_and_point_reflection(self):
        self.assertEqual(overlay.replay_point(overlay.PIVOT), overlay.JOINT)
        for native, target in [((1, 0, 0), (0, 0, 1)), ((0, 1, 0), (-1, 0, 0)),
                               ((0, 0, 1), (0, 1, 0))]:
            p = overlay.replay_point(V.add(overlay.PIVOT, native))
            self.assertLess(math.dist(p, V.add(overlay.JOINT, target)), 1e-12)
        pivot = V.add((-.01, 0., -.26), turn((0., 1., 0.), -2*math.atan(.002), (0., 0., .065)))
        self.assertLess(math.dist(pivot, overlay.PIVOT), 1e-12)

    def test_intrinsic_order_mirroring_and_fixed_elbow(self):
        drawings = overlay.poses()
        for side in overlay.SIDES:
            model = overlay.parameters(side)
            lengths = []
            for pose in overlay.POSES:
                a, b, c = model['axes']
                x, y, z = overlay.angles(side, pose)
                limb = drawings[pose][side]
                fore = turn(c, z, model['hand'])
                displacement = turn(a, x, turn(b, y, V.add(model['elbow'], fore)))
                hand = overlay.replay_point(V.add(model['shoulder'], displacement))
                self.assertLess(math.dist(hand, limb['hand_centre']), 1e-12)
                lengths.append(math.dist(limb['shoulder'], limb['hand_centre']))
            self.assertAlmostEqual(*lengths)
        r = drawings['wider']['right']
        self.assertAlmostEqual(r['elbow'][2], r['shoulder'][2])
        self.assertAlmostEqual(r['elbow'][0], .17+math.sqrt(3/2)*.18)

    def test_segment_limits_spheres_capsules_and_tolerance(self):
        for axis in [[(0., 0., 0.)]*2, [(0., -1., 0.), (0., 1., 0.)]]:
            shape = dict(axis=axis, radius_m=.2)
            for x, expected in [(.5, 'outside'), (.2, 'unresolved'), (.1, 'inside')]:
                gap, t, _ = overlay.distance([(1., 0., 0.), (x, 0., 0.)], shape)
                self.assertAlmostEqual(t, 1.)
                self.assertAlmostEqual(gap, x-.2)
                self.assertEqual(overlay.classify(gap), expected)
        with self.assertRaises(ValueError):
            overlay.classify(float('nan'))


class SavedComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads(overlay.PLAN.with_name('summary.json').read_bytes())
        cls.movie = json.loads((overlay.ROOT/overlay.SOURCE['replay']).read_bytes())

    def test_inputs_grid_and_plot(self):
        self.assertEqual(self.saved['hashes'], overlay.hashes())
        self.assertEqual(self.saved['hashes'][overlay.SOURCE['replay']], overlay.SOURCE['replay_sha256'])
        self.assertEqual(self.saved['paired'], {'outside_to_inside': 7394})
        plot = self.saved['plot']
        self.assertEqual(plot['poses'], json.loads(json.dumps(overlay.poses())))
        first = self.movie['runs'][3]['frames'][0]
        self.assertEqual((plot['kg'], plot['t_s']), (90, 0.))
        for side in overlay.SIDES:
            for i, key in enumerate(('eye', 'anchor')):
                world = V.add(plot['origin_world_m'], V.rotate(plot['upper_q'], plot['lines'][side][i]))
                self.assertLess(math.dist(world, first[side+'_'+key]), 1e-12)
        for invalid in [dict(first, joint=first['upper']), dict(first, right_eye=first['left_eye'])]:
            with self.assertRaises(ValueError):
                overlay.lines(invalid)

    def test_independent_witnesses_for_each_line(self):
        drawings = self.saved['plot']['poses']
        bound = max(abs(point[0])+part['radius_m'] for limb in drawings['closer'].values()
                    for part in limb['parts'].values() for point in part['axis'])
        for run, saved in zip(self.movie['runs'], self.saved['runs'], strict=True):
            self.assertEqual(saved['kg'], run['person_kg'])
            n = len(run['frames'])*2
            self.assertEqual(saved['paired'], {'outside_to_inside': n})
            self.assertEqual(saved['poses']['closer']['counts'], {'outside': n})
            self.assertEqual(saved['poses']['wider']['counts'], {'inside': n})
            for frame in run['frames']:
                q, u = frame['upper_q'], frame['upper']
                right = V.rotate(q, (1., 0., 0.))
                for side in overlay.SIDES:
                    a, b = (frame[side+'_'+k] for k in ('eye', 'anchor'))
                    sign = 1 if side == 'right' else -1
                    # A separating plane proves the closer pose stays outside.
                    for point in (a, b):
                        self.assertGreater(sign*V.dot(V.sub(point, u), right), bound+overlay.TOL)
                    # A point inside each end cap suffices for the wider pose.
                    d = V.sub(b, a)
                    for name, i in [('upper_arm', 1), ('forearm', 0)]:
                        part = drawings['wider'][side]['parts'][name]
                        centre = V.add(u, V.rotate(q, part['axis'][i]))
                        t = V.dot(V.sub(centre, a), d)/V.dot(d, d)
                        self.assertTrue(0 < t < 1)
                        self.assertLess(math.dist(centre, V.add(a, V.scale(d, t))),
                                        part['radius_m']-overlay.TOL)


if __name__ == '__main__':
    unittest.main()
