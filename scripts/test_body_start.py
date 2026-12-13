"""Offline replay and independent checks of the recorded starting states."""
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from scripts import body_start as s


class BodyStart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((s.ROOT/'project/body-start.json').read_bytes())

    def test_manifest_and_gates(self):
        for path, digest in self.data['hashes'].items():
            self.assertEqual(sha256((s.ROOT/path).read_bytes()).hexdigest(), digest)
        self.assertEqual([r['kg'] for r in self.data['cases']], [110, 120])
        self.assertEqual(self.data['limits'],dict(speed=.005, angular_speed=.01, joint_gap=1e-7,
                                                linear_acceleration=.05, angular_acceleration=.05))
        for row in self.data['cases']:
            old = row['original']
            changed = row['changed_frozen']
            saved = row['changed_rebalanced_record']
            self.assertIsNone(saved['active_initial'])
            for case in (old, saved):
                self.assertTrue(case['accepted'] and all(case['gates'].values()))
                self.assertLessEqual(case['residual']['max_wrench_error_si'],1e-7)
                self.assertGreater(case['residual']['share'],.1)
            self.assertFalse(changed['accepted'])
            self.assertEqual({k for k,v in changed['gates'].items() if not v},
                             {'linear_acceleration','angular_acceleration'})
            for key in ('linear_acceleration','angular_acceleration'):
                self.assertGreater(changed['frozen_derivative'][key], .05)
            self.assertEqual(old['frozen_normal_N'],changed['frozen_normal_N'])
            self.assertEqual(old['residual']['share'],changed['residual']['share'])
            expected = 113.388736590 if row['kg']==110 else 127.215795190
            self.assertAlmostEqual(changed['residual']['normal_error_N'],expected,places=8)

    @unittest.skipUnless((s.study.span_replay.TRACES/'110kg-0.25ms.json').exists(),
                         'Requires archived starting frames')
    def test_replay_without_settling_or_adjustment(self):
        blocked = AssertionError('Expected only instantaneous evaluations')
        with patch.object(s.p.yoke, '_settle', side_effect=blocked), \
             patch.object(s.rows.transition, '_rk4_step', side_effect=blocked), \
             patch.object(s.nominal.span, 'solve', side_effect=blocked), \
             patch.object(s.nominal.screen, 'run_case', side_effect=blocked):
            self.assertEqual(s.report(),self.data)

    @unittest.skipUnless((s.study.span_replay.TRACES/'110kg-0.25ms.json').exists(),
                         'Requires archived starting frames')
    def test_active_normal_from_mass_weighted_position(self):
        scenario = s.nominal.span.start.scenario()
        for row in self.data['cases']:
            kg = row['kg']
            raw = json.loads((s.study.span_replay.TRACES/f'{kg}kg-0.25ms.json').read_bytes())
            y = raw['frames'][0]['body_state_26']
            c = raw['inputs']
            for case in (row['original'], row['changed_frozen']):
                equipment = c['equipment']
                lower = kg*case['lower_fraction'] + equipment['mass_kg']*equipment['lower_fraction']
                weight = lower/(kg+equipment['mass_kg'])
                z = weight*y[2]+(1-weight)*y[15]
                vz = weight*y[9]+(1-weight)*y[22]
                depth = z+c['geometry']['wall_standoff_m']-scenario.wall_plane_z_m
                self.assertGreater(depth,0.)
                force = depth*scenario.wall_stiffness_n_per_m+max(0.,vz)*scenario.wall_damping_n_s_per_m
                self.assertAlmostEqual(force,case['active_normal_N'],delta=1e-8)


if __name__=='__main__':
    unittest.main()
