"""Offline controls for the shared-spacing E04 motion study. No integrations."""
from copy import deepcopy
import json
import math
import unittest

from scripts import span_motion as study


class Geometry(unittest.TestCase):
    def test_registration_ignores_target_and_rejects_a_separated_row(self):
        s = study.span.start.scenario()
        q = study.V.quat_from_axis_angle((1., 2., 3.), .15)
        kin = dict(ql=q, pl=(0., 0., s.wall_plane_z_m), vl=(0., 0., 0.),
                   wl=(0., 0., 0.), com=(0., 0., 0.))
        pair = tuple(study.V.rotate(study.V.quat_conjugate(q), t)
                     for t in [(0., -.3, .01), (0., .3, .03)])
        pose = dict(angle_rad=.01, translation_m=.01)
        tips, audit = study.register(s, kin, None, None, pair=pair, setting=pose)
        self.assertEqual(tips, tuple(study.span.posed(kin, pair, .01, .01)))
        self.assertAlmostEqual(math.dist(*pair), math.dist(*tips), places=13)
        self.assertTrue(all(c > 0 for c in audit['initial_compressions_m']))
        with self.assertRaises(ValueError):
            study.register(s, kin, None, None, pair=pair, setting=dict(pose, translation_m=-.02))


class Receipts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(study.PROTOCOL.with_name('summary.json').read_bytes())
        cls.records = cls.data['rows']
        cls.hashes, cls.reference, cls.poses, cls.active = study.checked_sources()

    def test_grid_and_archived_starts(self):
        self.assertTrue(self.data['sources_unchanged'])
        self.assertEqual(self.hashes, self.data['hashes'])
        self.assertEqual([[r['kg'], r['dt_s']] for r in self.records], study.PLAN['cases_kg_dt_s'])
        for r, old in zip(self.records, self.active, strict=True):
            self.assertEqual(r['checks'], study.assess(r, old))
            self.assertTrue(r['checks']['matched_start'])
            self.assertEqual(len(r['frames_hash']), 64)
            self.assertEqual(r['trace_file'], f"{r['kg']:g}kg-{r['dt_s']*1000:g}ms.json")
            self.assertEqual(r['checks']['mission'], all(r['decision']['checks'].values()))
            for key, passed in r['numerical_gates'].items():
                self.assertEqual(passed, 0 <= r['energy'][key] <= study.LIMITS[key])

    def test_pose_and_reactions_from_archived_world_coordinates(self):
        runs = {r['person_kg']: r for r in json.loads(study.span.start.REPLAY.read_bytes())['runs']}
        pair = self.reference['summary']['row_audit']['local_tips_m']
        s = study.span.start.scenario()
        for r in self.records:
            run = runs[r['kg']]
            raw = (study.span.start.verified(run['source'], run['sha256']) if r['dt_s'] == .0005
                   else json.loads(study.baseline.archive(int(r['kg']), r['dt_s']).read_bytes()))
            f, target = raw['frames'][0], raw['samples'][0]
            y = f['body_state_26']
            kin = dict(pl=y[:3], ql=study.V.quat_normalize(y[3:7]))
            a = r['summary']['row_audit']
            pose = self.poses[r['kg']]
            for key in ('angle_rad', 'translation_m'):
                self.assertEqual(a[key], pose[key])
            # Independent world X rotation about the original midpoint.
            points = study.world_points(kin, pair)
            mid = [(x+z)/2 for x, z in zip(*points)]
            c, sn = math.cos(a['angle_rad']), math.sin(a['angle_rad'])
            actual = study.world_points(kin, a['local_tips_m'])
            for i, (x0, y0, z0) in enumerate(points):
                dy, dz = y0-mid[1], z0-mid[2]
                expected = x0, mid[1]+c*dy-sn*dz, mid[2]+sn*dy+c*dz+a['translation_m']
                self.assertLess(math.dist(actual[i], expected), 1e-12)
                x, h, z = actual[i]
                self.assertAlmostEqual(h, a['initial_y_m'][i])
                speed = y[9]+y[10]*(h-y[1])-y[11]*(x-y[0])
                load = (s.wall_stiffness_n_per_m*(z-s.wall_plane_z_m)
                        + s.wall_damping_n_s_per_m*max(0., speed))/2
                self.assertAlmostEqual(load, a['initial_normals_N'][i])
            lo, hi = a['initial_normals_N']
            self.assertAlmostEqual(lo+hi, target['wall_normal_n'])
            self.assertAlmostEqual((lo*actual[0][1]+hi*actual[1][1])/(lo+hi), target['wall_cop_m'][1])
            self.assertEqual(a['reference_span_m'], math.dist(*pair))

    def test_complete_audits_and_negative_controls(self):
        for r in self.records:
            s = r['summary']
            n = round(s['elapsed_time_s']/r['dt_s'])
            self.assertEqual(s['contact_audit']['evaluations'], 4*n+1)
            a = s['row_audit']
            self.assertEqual(a['evaluations'], 5*n+1)
            self.assertEqual(a['span_evaluations'], 5*n+1)
            self.assertGreater(a['minimum_vertical_separation_m'], 0.)
            self.assertEqual(a['minimum_share'] >= .1, a['below_share_evaluations'] == 0)
            self.assertEqual(min(a['minimum_normal_N']) > 0, not any(a['loss_evaluations']))
        for key, value, gate in [('max_power_difference_W', 1.01e-9, 'power'),
                                 ('maximum_utilization', .801, 'utilization'),
                                 ('minimum_share', .099, 'row_share'),
                                 ('loss_evaluations', [0, 1], 'both_loaded'),
                                 ('maximum_span_error_m', 1.01e-12, 'span'),
                                 ('span_evaluations', 0, 'span')]:
            altered = deepcopy(self.records[0])
            altered['summary']['row_audit'][key] = value
            self.assertFalse(study.assess(altered, self.active[0])[gate])

    def test_control_pairs_and_decision(self):
        centre, = [r for r in self.records if r['kg'] == 90]
        control = self.data['control_90kg']
        for k, v in study.baseline.pair(centre, self.reference).items():
            self.assertEqual(control[k], v)
        self.assertEqual(control['same_trajectory_hash'],
                         centre['trajectory_hash'] == self.reference['trajectory_hash'])
        pairs = [study.baseline.pair(*(r for r in self.records if r['kg'] == mass)) for mass in (60, 120)]
        self.assertEqual(pairs, self.data['comparisons'])
        passed = all(all(r['checks'].values()) for r in self.records)
        agreement = all(p['agreement'] for p in pairs + [control])
        self.assertEqual(passed and agreement, self.data['retain_for_modelling'])


if __name__ == '__main__':
    unittest.main()
