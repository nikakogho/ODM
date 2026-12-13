"""Independent position and moment checks for the saved rigid-pair starts."""
import json
import math
import unittest

from scripts import contact_span as span


class RigidPairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads((span.STUDY/'summary.json').read_bytes())
        cls.s = span.start.scenario()
        cls.poses = {r['person_kg']: span.start.initial(r, cls.s)
                     for r in json.loads(span.start.REPLAY.read_bytes())['runs']}
        cls.ref = cls.poses[90][2]

    def test_reproduce(self):
        self.assertEqual(span.report(), self.result)
        self.assertEqual([r['kg'] for r in self.result['cases']], list(range(60,121,10)))
        for r in self.result['cases']:
            self.assertTrue(r['matched'])
            self.assertLessEqual(r['distance_error_m'], 1e-12)
            self.assertGreaterEqual(r['share'], .1)

    def test_zero_control_and_missing_root(self):
        middle = self.result['cases'][3]
        self.assertEqual(middle['angle_rad'], 0.)
        self.assertAlmostEqual(middle['translation_m'], 0., delta=1e-12)
        kin, target, _ = self.poses[120]
        self.assertFalse(span.solve(self.s, kin, target, self.ref, .0001)['matched'])

    def test_direct_world_geometry_and_moments(self):
        s = self.s
        for r in self.result['cases']:
            kin, target, _ = self.poses[r['kg']]
            arms = [span.V.rotate(kin['ql'], arm) for arm in self.ref]
            mid_y, mid_z = [sum(v[j] for v in arms)/2 for j in (1,2)]
            co, si = math.cos(r['angle_rad']), math.sin(r['angle_rad'])
            points, forces = [], []
            for x,y,z in arms:
                dy, dz = y-mid_y, z-mid_z
                ry = mid_y+co*dy-si*dz
                rz = mid_z+si*dy+co*dz+r['translation_m']
                points.append(tuple(t+a for t,a in zip(kin['pl'],(x,ry,rz))))
                depth = points[-1][2] - s.wall_plane_z_m
                speed = kin['vl'][2]+kin['wl'][0]*ry-kin['wl'][1]*x
                self.assertGreater(depth, 0.)
                force = (depth*s.wall_stiffness_n_per_m+max(0.,speed)*s.wall_damping_n_s_per_m)/2
                self.assertTrue(0 < force < s.wall_capacity_n/2)
                forces.append(force)
            self.assertAlmostEqual(math.dist(*points), math.dist(*self.ref), delta=1e-12)
            self.assertAlmostEqual(sum(forces),target.normal_n,delta=1e-7)
            for origin, torque in [(kin['pl'],target.torque_about_lower_n_m),
                                    (kin['com'],target.moment_about_com_n_m)]:
                mx = -sum(n*(p[1]-origin[1]) for p,n in zip(points,forces))
                my = sum(n*(p[0]-origin[0]) for p,n in zip(points,forces))
                self.assertLess(math.dist((mx,my,0.),torque),1e-7)
