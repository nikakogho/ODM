"""Independent controls for static segment distances and pose accounting."""
from copy import deepcopy
import json
import math
import unittest

from scripts.contact_clearance import PLAN, along, counts, nearest, report, scene


class SegmentControls(unittest.TestCase):
    def setUp(self):
        self.line = [[-1., 0., 0.], [1., 0., 0.]]

    def test_crossing_is_invisible_to_endpoint(self):
        route = [[0., -1., 0.], [0., 1., 0.]]
        self.assertEqual(nearest(self.line, route, True)['distance_m'], 1.)
        self.assertEqual(nearest(self.line, route)['distance_m'], 0.)

    def test_skew_interior_minimum_is_symmetric(self):
        route = [[.5, -1., 2.], [.5, 3., 2.]]
        fwd, rev = nearest(self.line, route), nearest(route, self.line)
        self.assertEqual(fwd['line_t'], .75)
        self.assertEqual(fwd['route_t'], .25)
        self.assertEqual(fwd['distance_m'], 2.)
        self.assertEqual(fwd['line_xyz'], rev['route_xyz'])
        self.assertEqual(fwd['route_xyz'], rev['line_xyz'])

    def test_parallel_and_zero_length(self):
        for route in ([[.5, 2., 0.], [4., 2., 0.]], [[0., 2., 0.]]*2):
            self.assertEqual(nearest(self.line, route)['distance_m'], 2.)
            self.assertEqual(nearest(route, self.line)['distance_m'], 2.)

    def test_both_endpoints_clamp(self):
        route = [[4., 4., 0.], [4., 5., 0.]]
        r = nearest(self.line, route)
        self.assertEqual((r['line_t'], r['route_t'], r['distance_m']), (1., 0., 5.))
        self.assertAlmostEqual(nearest(self.line, route, True)['distance_m'], math.sqrt(34.))

    def test_touch_counts_and_exact_gap_does_not_fail(self):
        scenes = [dict(point=dict(distance_m=.020), proxy=dict(distance_m=.010))]
        r = counts(scenes, 10, 10)
        self.assertEqual((r['overlap_missed'], r['shortfall_missed']), (1, 1))
        self.assertEqual(r['point_gap_shortfall'], 0)
        self.assertEqual(counts(scenes, 0, 10)['proxy_gap_shortfall'], 0)


class ClearanceReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = report()

    def test_unshifted_lateral_offset(self):
        c = deepcopy(self.result['config'])
        s = scene(c, 0., 0., c['anchor_y_m'], [], 1e-10)
        eye, anchor = s['lines'][1]
        x, y, _ = s['routes'][3][1]
        crossing = along([eye, anchor], (y-eye[1])/(anchor[1]-eye[1]))
        self.assertAlmostEqual((crossing[0]-x)*1000, 27.4166666667)
        self.assertLess(s['proxy']['distance_m'], crossing[0]-x)
        self.assertEqual(c, self.result['config'])

    def test_every_pose_once_and_each_nearest_pair_reconstructs(self):
        for layout in self.result['by_mass']:
            ids = []
            for s in layout['scenes']:
                for index in s['pose_indices']:
                    pose = self.result['poses'][index]
                    self.assertEqual((pose['height_m'], pose['rise_m']),
                                     (s['height_m'], s['rise_m']))
                    ids.append(index)
                for key in ('point', 'proxy'):
                    pair = s[key]
                    self.assertEqual(pair['line'], 0)
                    for name in ('line', 'route'):
                        t = pair[name+'_t']
                        self.assertTrue(0 <= t <= 1)
                        segment = s[name+'s'][pair[name]]
                        self.assertEqual(along(segment, t), pair[name+'_xyz'])
                    self.assertAlmostEqual(math.dist(pair['line_xyz'], pair['route_xyz']),
                                           pair['distance_m'])
                    reflected = nearest(s['lines'][1], s['routes'][pair['route'] ^ 1],
                                        key == 'point')
                    self.assertAlmostEqual(reflected['distance_m'], pair['distance_m'])
                self.assertEqual(s['point']['route_t'], 1.)
                self.assertGreater(s['point']['distance_m'], s['proxy']['distance_m'])
            self.assertEqual(sorted(ids), list(range(54)))

    def test_counts_and_saved_report(self):
        saved = json.loads((PLAN.parent / 'summary.json').read_bytes())
        self.assertEqual(saved, self.result)
        stats = self.result['stats']
        self.assertEqual((stats['unique_scenes'], stats['cases']), (72, 432))
        self.assertTrue(stats['separated'])
        self.assertEqual([r['shortfall_missed'] for r in stats['by_scene']], [1, 3, 10, 27])
        self.assertEqual([r['overlap_missed'] for r in stats['by_case']], [0, 0, 8, 62])


if __name__ == '__main__':
    unittest.main()
