"""Offline evidence checks. These tests never integrate a trajectory."""
from copy import deepcopy
import json
import math
import unittest

from scripts import body_balance as run


ROOT = run.study.ROOT


class Balance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT/'project/body-balance.json').read_bytes())
        cls.rows = cls.data['rows']

    def test_one_input_change(self):
        base = dict(person=dict(mass_kg=90, lower_fraction=.50), equipment=dict(mass_kg=67))
        cfg = deepcopy(base)
        cfg['person']['lower_fraction'] = .55
        self.assertTrue(run.changed_only(base, cfg))
        cfg['equipment']['mass_kg'] += .01
        self.assertFalse(run.changed_only(base, cfg))
        self.assertFalse(run.changed_only(base, base))
        self.assertIsNone(run.delta(None, 3.2))
        self.assertIsNone(run.delta(3.2, None))

    def test_manifest(self):
        before, _, refs, prior = run.source()
        self.assertEqual(self.data['hashes'], before)
        self.assertTrue(self.data['sources_unchanged'])
        self.assertFalse(self.data['prior_disturbance_verified'])
        self.assertEqual(self.data['protocol'], run.PROTOCOL)
        grid = [(k, 0, .0005 if k <= 100 else .00025) for k in range(60, 121, 10)]
        grid += [(110, 1, .00025), (120, 1, .00025)]
        self.assertEqual([(r['kg'], r['sign'], r['dt_s']) for r in self.rows], grid)
        for r in self.rows:
            kg, sign, dt = r['kg'], r['sign'], r['dt_s']
            ref = refs[kg, dt]
            if sign:
                ref, = (v for v in prior['rows'] if (v['kg'],v['sign'],v['dt_s']) == (kg,sign,dt))
                self.assertEqual(r['reference']['checks'], ref['checks'])
                self.assertIsNone(r['reference']['peak_sampled_rad'])
                self.assertFalse(ref['checks']['reconstruction'])
            for key in ('input_hash','initialization_hash','frames_hash','trajectory_hash','transitions'):
                self.assertEqual(r['reference'][key], ref[key])
            self.assertEqual(r['change'], run.compare(r['reference'], r['changed']))

    @unittest.skipUnless((run.study.span_replay.TRACES/'60kg-0.5ms.json').exists(),
                         'Archived full controls are local')
    def test_old_controls_independent_angle(self):
        _, _, refs, _ = run.source()
        ref = run.tilt_replay
        q0 = ref.verified(ref.CHECKPOINT, ref.CHECKPOINT_SHA)['runtime']['body_state_26'][3:7]
        for r in self.rows[:7]:
            record = refs[r['kg'],r['dt_s']]
            raw = json.loads((run.study.span_replay.TRACES/record['trace_file']).read_bytes())
            run.study.span_replay.verify_trace(raw, record)
            def angle(f):
                q = f['body_state_26'][3:7]
                product = math.fsum(a*b for a,b in zip(q,q0,strict=True))
                return 2*math.acos(min(1., abs(product)/(math.hypot(*q)*math.hypot(*q0))))
            control = r['reference']
            self.assertAlmostEqual(max(map(angle,raw['frames'])),control['peak_sampled_rad'],delta=1e-9)
            self.assertLess(control['reconstruction']['max_error_N'],1e-8)
            cfg = deepcopy(raw['inputs'])
            cfg['person']['lower_fraction'] = .55
            self.assertEqual(run.digest(cfg),r['changed']['input_hash'])

    def test_mass_and_onset(self):
        controls = {r['kg']:r for r in self.rows if r['sign']==0}
        for r in self.rows:
            kg, case = r['kg'], r['changed']
            self.assertTrue(all(r['audit'].values()), (kg, r['audit']))
            self.assertLess(r['elapsed_wall_s'], 600)
            self.assertTrue(r['setting']['matched'])
            self.assertTrue(all(case['preparation'].values()))
            self.assertFalse(case['checks']['matched_start'])
            base = controls[kg]['reference']['masses']
            for k, shift in (('lower_mass_kg', .05*kg), ('upper_mass_kg', -.05*kg), ('total_mass_kg', 0)):
                self.assertAlmostEqual(case['masses'][k],base[k]+shift,places=10)
            self.assertEqual(case['prefix']['count'],76)
            control = controls[kg]['changed']
            self.assertEqual(case['prefix'],control['prefix'])
            self.assertEqual(case['initialization_hash'],control['initialization_hash'])
            self.assertEqual(r['setting'],controls[kg]['setting'])
            a = case['exposure']
            self.assertAlmostEqual(a['impulse_Nms'],a['amplitude_Nm']*(round(case['elapsed_time_s']/r['dt_s'])*r['dt_s']-2),delta=1e-7)
            self.assertEqual(a['evaluations'],a['derivatives'])

    def test_preserve_outcomes(self):
        count = differences = 0
        for r in self.rows:
            kg, sign, old, changed = r['kg'], r['sign'], r['reference'], r['changed']
            self.assertTrue(changed['execution_completed'])
            self.assertIsNone(changed['failure'])
            self.assertTrue(all(changed['mission_checks'].values()))
            self.assertTrue(all(changed['numerical_gates'].values()))
            self.assertEqual(changed['fault_code'],'NONE')
            self.assertLess(changed['peak_sampled_rad'],.2)
            self.assertIsNone(changed['first_sensor_fault_s'])
            self.assertIsNone(changed['first_sampled_loss_s'])
            self.assertEqual(changed['support']['loss_evaluations'],[0,0])
            self.assertEqual(changed['frame_audit']['kind'],'paired')
            self.assertEqual(changed['sample_count'],changed['frame_count'])
            count += changed['sample_count']
            for e in changed['label_differences']:
                differences += 1
                self.assertNotEqual(e['frame'][0],e['sensor'][0])
                self.assertEqual(e['frame'][1],e['sensor'][1])
            failed = {k for k,v in changed['checks'].items() if not v}
            self.assertEqual(failed,{'matched_start','row_share'} if (kg,sign)==(120,1) else {'matched_start'})
            self.assertEqual(changed['checks']['row_share'],changed['support']['minimum_share'] >= .1)
            if sign:
                self.assertEqual(old['fault_code'],'BODY_TILT_LIMIT')
                self.assertEqual(old['first_sensor_fault_s'],5.28 if kg==110 else 4.)
                self.assertEqual(old['first_sampled_loss_s'],2.42 if kg==110 else 2.18)
                self.assertEqual(old['exposure']['amplitude_Nm'],changed['exposure']['amplitude_Nm'])
                self.assertAlmostEqual(changed['peak_sampled_rad'],.007862 if kg==110 else .008876,delta=5e-7)
            else:
                self.assertEqual(r['change']['peak_sampled_rad']>0,kg==120)
        self.assertEqual((count,differences),(4732,17))


if __name__ == '__main__':
    unittest.main()
