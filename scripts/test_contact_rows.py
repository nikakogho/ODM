"""Static constitutive controls and archived checks for the E04 two-row comparison."""
import json
from types import SimpleNamespace
import unittest

from scripts import contact_rows as rows


class RowControls(unittest.TestCase):
    def setUp(self):
        self.s = SimpleNamespace(wall_plane_z_m=1., wall_stiffness_n_per_m=200.,
                                 wall_damping_n_s_per_m=20., wall_capacity_n=100.,
                                 wall_half_width_m=.5, wall_half_height_m=1.)
        self.kin = dict(pl=(0., 0., 0.), com=(0., .1, 0.), ql=(1., 0., 0., 0.),
                        vl=(0., 0., 0.), wl=(0., 0., 0.))
        self.tips = ((0., -.3, 1.1), (0., .3, 1.2))

    def evaluate(self, **updates):
        return rows.evaluate_rows(self.s, {**self.kin, **updates}, self.tips)

    def test_compression_and_two_moment_origins(self):
        wall, normals, _ = self.evaluate()
        self.assertAlmostEqual(normals[0], 10.)
        self.assertAlmostEqual(normals[1], 20.)
        self.assertAlmostEqual(wall.cop_world_m[1], .1)
        self.assertEqual(wall.cop_world_m[2], 1.)
        self.assertAlmostEqual(wall.force_n[2], -30.)
        self.assertAlmostEqual(wall.torque_about_lower_n_m[0], -3.)
        self.assertAlmostEqual(wall.moment_about_com_n_m[0], 0.)
        self.assertAlmostEqual(wall.utilization, .4)

    def test_one_and_both_separated_no_attraction(self):
        one, loads, _ = self.evaluate(pl=(0., 0., -.15), vl=(0., 0., 1.))
        self.assertEqual(loads[0], 0.)
        self.assertAlmostEqual(one.normal_n, 15.)
        self.assertAlmostEqual(one.cop_world_m[1], .3)
        free, loads, _ = self.evaluate(pl=(0., 0., -.25), vl=(0., 0., 1.))
        self.assertEqual(loads, [0., 0.])
        self.assertEqual(free.force_n, rows.ZERO)
        self.assertEqual(free.torque_about_lower_n_m, rows.ZERO)
        self.assertEqual(free.moment_about_com_n_m, rows.ZERO)
        self.assertEqual(free.utilization, 0.)
        self.assertFalse(free.saturated)

    def test_closing_damping_uses_tip_velocity_and_correct_power(self):
        wall, n, error = self.evaluate(wl=(1., 0., 0.))
        self.assertAlmostEqual(n[0], 10.)  # opening
        self.assertAlmostEqual(n[1], 23.)  # closing by 0.3 per second
        self.assertAlmostEqual(error, 0.)
        self.assertAlmostEqual(wall.torque_about_lower_n_m[0], -3.9)
        wall, n, _ = self.evaluate(vl=(0., 0., 10.))
        self.assertEqual(n, [50., 50.])
        self.assertTrue(wall.saturated)
        self.assertEqual(wall.utilization, 1.)

    def test_loaded_equilibrium_with_nonzero_velocity_and_rotation(self):
        kin = dict(self.kin, vl=(0., 0., .12), wl=(.4, .01, 0.),
                   ql=rows.V.quat_from_axis_angle((1., 0., 0.), .24))
        target = self.evaluate()[0]
        tips, data = rows.calibrate(self.s, kin, target, [-.3, .3])
        self.assertAlmostEqual(data['initial_compressions_m'][0], .1)
        self.assertAlmostEqual(data['initial_compressions_m'][1], .176)
        actual, _, power = rows.evaluate_rows(self.s, kin, tips)
        self.assertLess(rows.wrench_error(target, actual), 1e-10)
        self.assertLess(power, 1e-10)
        moved = rows.evaluate_rows(self.s, self.kin, tips)[0]
        self.assertGreater(rows.wrench_error(target, moved), 1.)

    def test_invalid_equilibrium_is_rejected(self):
        target = self.evaluate()[0]
        for heights in ([.3, -.3], [.2, .3], [.2, .2]):
            with self.assertRaises(ValueError):
                rows.calibrate(self.s, self.kin, target, heights)
        with self.assertRaises(ValueError):
            rows.calibrate(self.s, dict(self.kin, vl=(0., 0., 10.)), target, [-.3, .3])

    def test_arbitrary_rotation_projection_and_moment_identity(self):
        kin = dict(self.kin, ql=rows.V.quat_from_axis_angle((1., -.2, .3), .1),
                   vl=(.03, -.07, .08), wl=(.21, .08, -.14))
        wall, loads, power = rows.evaluate_rows(self.s, kin, self.tips)
        points = [rows.V.rotate(kin['ql'], tip) for tip in self.tips]
        for centre, actual in ((kin['pl'], wall.torque_about_lower_n_m),
                               (kin['com'], wall.moment_about_com_n_m)):
            self.assertAlmostEqual(-sum((p[1]-centre[1])*n for p, n in zip(points, loads)), actual[0])
            self.assertAlmostEqual(sum((p[0]-centre[0])*n for p, n in zip(points, loads)), actual[1])
            self.assertEqual(actual[2], 0.)
        self.assertLess(power, 1e-10)


class SavedStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads(rows.PROTOCOL.with_name('summary.json').read_bytes())

    def test_input_binding_and_complete_grid(self):
        hashes, active = rows.checked_sources()
        self.assertEqual(hashes, self.result['hashes'])
        self.assertTrue(self.result['sources_unchanged'])
        self.assertEqual(len(self.result['rows']), 5)
        for row, old in zip(self.result['rows'], active, strict=True):
            self.assertEqual(row['checks'], rows.assess(row, old))
            self.assertTrue(row['checks']['matched_start'])
            self.assertEqual(row['checks']['mission'], row['decision']['reduced_pad_case_passed'])
            self.assertEqual(row['decision']['reduced_pad_case_passed'],
                             all(row['decision']['checks'].values()))

    def test_geometry_and_independent_initial_split(self):
        config = json.loads(rows.FIXTURE.read_bytes())
        inverse = json.loads(rows.INVERSE.read_bytes())
        laws = json.loads((rows.ROOT / 'simulation/scenarios/integration_i2_supported_transition_3d.json')
                          .read_bytes())['wall_contact']
        for r in self.result['rows']:
            raw = json.loads(rows.baseline.archive(int(r['kg']), r['dt_s']).read_bytes())
            start = raw['frames'][0]
            q = start['body_state_26'][3:7]
            velocity, omega = start['body_state_26'][7:10], start['body_state_26'][10:13]
            base = start['lower_com_m']
            a = r['summary']['row_audit']
            eye_y = sum(line['eye_m'][1] for line in start['lines'].values())/2
            for j, normal in enumerate(a['initial_normals_N']):
                arm = rows.V.rotate(q, a['local_tips_m'][j])
                x, y, z = rows.V.add(arm, base)
                self.assertAlmostEqual(x, 0.)
                self.assertAlmostEqual(y, eye_y+config['roller_rows_y_m'][j]-config['eye_y_m'])
                depth = z-laws['plane_z']['value']
                speed = velocity[2]+omega[0]*arm[1]-omega[1]*arm[0]
                self.assertAlmostEqual(depth, a['initial_compressions_m'][j])
                self.assertAlmostEqual(normal, (laws['normal_stiffness']['value']*depth+
                                                laws['normal_damping']['value']*max(0., speed))/2)
            low, high = a['initial_normals_N']
            expected, = [case['high_initial'] for case in inverse['cases'] if case['kg'] == r['kg']]
            # Replay geometry in the viewer is rounded independently.
            self.assertAlmostEqual(high/(low+high), expected, delta=1e-6)

    def test_clock_initial_loads_and_energy(self):
        for row in self.result['rows']:
            s = row['summary']
            a = s['row_audit']
            ticks = round(s['elapsed_time_s']/row['dt_s'])
            self.assertEqual(a['evaluations'], 5*ticks+1)
            self.assertEqual(s['contact_audit']['evaluations'], 4*ticks+1)
            self.assertLess(a['max_power_difference_W'], 1e-9)
            archived = rows.baseline.archive(int(row['kg']), row['dt_s'])
            raw = json.loads(archived.read_bytes())
            start = raw['samples'][0]
            lo, hi = a['initial_y_m']
            low, high = a['initial_normals_N']
            self.assertAlmostEqual(low+high, start['wall_normal_n'])
            self.assertAlmostEqual((low*lo+high*hi)/(low+high), start['wall_cop_m'][1])
            self.assertTrue(all(u > 0 for u in a['initial_compressions_m']))
            self.assertLessEqual(a['initial_wrench_error'], 1e-7)
            for key in row['numerical_gates']:
                self.assertEqual(row['numerical_gates'][key], 0 <= row['energy'][key] <= rows.LIMITS[key])
            for index in (0, 1):
                self.assertEqual(a['loss_evaluations'][index] > 0, a['minimum_normal_N'][index] == 0.)
            self.assertEqual(row['checks']['row_share'], a['minimum_share'] >= .1)

    def test_pairs_are_distinct_from_mission_and_contact_success(self):
        successful = all(all(r['checks'].values()) for r in self.result['rows'])
        self.assertEqual(len(self.result['comparisons']), 2)
        for kg, pair in zip((60, 120), self.result['comparisons']):
            a, b = [r for r in self.result['rows'] if r['kg'] == kg]
            self.assertEqual(pair, rows.baseline.pair(a, b))
            self.assertEqual(pair['checks']['rise'], pair['rise_difference_m'] <= .002)
            self.assertEqual(pair['checks']['peak'], pair['peak_difference_n'] <= 2.)
            successful &= pair['agreement']
        self.assertEqual(self.result['retain_for_modelling'], successful)


if __name__ == '__main__':
    unittest.main()
