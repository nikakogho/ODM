"""Offline controls for carried-mass results. Does not run new integrations."""
from copy import deepcopy
import json
import unittest

from scripts import carried_balance as study


class Configuration(unittest.TestCase):
    def test_copy_preserves_other_inputs_and_rejects_another_distribution(self):
        old = dict(person=dict(mass_kg=60, lower_fraction=.50),
                   equipment=dict(mass_kg=66.7, lower_fraction=.45), other=[123])
        snapshot = deepcopy(old)
        trial = study.configuration(old,62.1)
        self.assertEqual(snapshot,old)
        self.assertEqual(trial['person'],dict(mass_kg=60,lower_fraction=.55))
        self.assertEqual(trial['equipment'],dict(mass_kg=62.1,lower_fraction=.45))
        self.assertEqual(trial['other'],[123])
        old['equipment']['lower_fraction']=.5
        with self.assertRaisesRegex(ValueError,'distribution'):
            study.configuration(old,62.1)


class Sensitivity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((study.ROOT/'project/carried-balance.json').read_bytes())
        cls.rows = {(r['kg'],r['sign'],r['variant']):r for r in cls.data['rows']}
        cls.hashes,_,cls.refs,cls.archive,cls.ledger = study.sources()

    def test_archived_controls_and_grid(self):
        self.assertEqual(self.data['protocol'],study.PLAN)
        self.assertEqual(self.hashes,self.data['hashes'])
        self.assertTrue(self.data['sources_unchanged'])
        self.assertTrue(self.data['baseline_reproduced'])
        self.assertEqual(len(self.data['rows']),12)
        self.assertEqual(set(self.rows),{(kg,sign,v) for kg in (60,90,120)
                                         for sign in (0,1) for v in ('original','retained')})
        for (kg,sign,variant),row in self.rows.items():
            self.assertEqual(row['dt_s'],.00025 if kg==120 else .0005)
            self.assertLess(row['elapsed_wall_s'],600)
            if variant=='original' and (kg,sign) in self.archive:
                prior = self.archive[kg,sign]
                self.assertEqual(row['case'],prior['changed'])
                self.assertEqual(row['setting_hash'],study.b.digest(prior['setting']))
            else:
                self.assertIsNone(row['audit']['prior_reproduction'])

    @unittest.skipUnless((study.b.study.span_replay.TRACES/'120kg-0.25ms.json').exists(),
                         'Archived initial inputs are local')
    def test_only_equipment_mass_differs_in_each_pair(self):
        for kg in (60,90,120):
            a = self.refs[kg,.00025 if kg==120 else .0005]
            raw = json.loads((study.b.study.span_replay.TRACES/a['trace_file']).read_bytes())
            study.b.study.span_replay.verify_trace(raw,a)
            cfg = deepcopy(raw['inputs'])
            cfg['person']['lower_fraction'] = .55
            for variant in ('original','retained'):
                if variant=='retained':
                    cfg['equipment']['mass_kg'] = self.ledger['retainedKg']
                for sign in (0,1):
                    self.assertEqual(study.b.digest(cfg),self.rows[kg,sign,variant]['case']['input_hash'])

    def test_mass_components_preparation_and_matched_disturbance(self):
        for (kg,sign,variant),row in self.rows.items():
            c = row['case']
            m = row['equipment_kg']
            key = 'originalKg' if variant=='original' else 'retainedKg'
            self.assertAlmostEqual(m,self.ledger[key],delta=1e-8)
            self.assertAlmostEqual(c['masses']['lower_mass_kg'],.55*kg+.45*m,places=10)
            self.assertAlmostEqual(c['masses']['upper_mass_kg'],.45*kg+.55*m,places=10)
            self.assertAlmostEqual(c['masses']['total_mass_kg'],kg+m,places=10)
            self.assertTrue(all(v for v in row['audit'].values() if v is not None))
            self.assertTrue(row['matched_equilibrium'])
            self.assertTrue(all(c['preparation'].values()))
            self.assertFalse(c['checks']['matched_start'])  # compared to old 50% starts
            quiet = self.rows[kg,0,variant]
            self.assertEqual(quiet['setting_hash'],row['setting_hash'])
            self.assertEqual(c['initialization_hash'],quiet['case']['initialization_hash'])
            self.assertEqual(c['prefix'],quiet['case']['prefix'])
            self.assertEqual(c['prefix']['count'],76)
            self.assertEqual(c['exposure']['amplitude_Nm'],
                             self.rows[kg,sign,'original']['case']['exposure']['amplitude_Nm'])
            self.assertEqual(c['exposure']['evaluations'],c['exposure']['derivatives'])
            self.assertEqual(c['exposure']['amplitude_Nm']>0,sign==1)

    def test_contact_and_mission_are_distinct(self):
        for row in self.rows.values():
            c = row['case']
            self.assertTrue(c['execution_completed'])
            self.assertIsNone(c['failure'])
            self.assertTrue(all(c['numerical_gates'].values()))
            self.assertEqual(c['checks']['row_share'],c['support']['minimum_share']>=.1)
            self.assertEqual(c['checks']['both_loaded'],not any(c['support']['loss_evaluations']))
            self.assertEqual(c['checks']['mission'],all(c['mission_checks'].values()))
            self.assertLess(c['reconstruction']['max_error_N'],1e-8)
            self.assertLess(c['reconstruction']['max_delay_s'],1e-8)
        baseline = self.rows[120,1,'original']['case']
        self.assertAlmostEqual(baseline['support']['minimum_share'],.04228854355709911)
        self.assertFalse(baseline['checks']['row_share'])
        self.assertTrue(baseline['checks']['mission'])

    def test_retained_contact_failure_and_recording_exceptions(self):
        repeated = []
        failed = []
        differences = []
        for key,row in self.rows.items():
            c = row['case']
            self.assertTrue(c['checks']['mission'])
            self.assertEqual(c['support']['loss_evaluations'],[0,0])
            self.assertIsNone(c['first_sampled_loss_s'])
            self.assertIsNone(c['first_sensor_fault_s'])
            self.assertLess(c['peak_sampled_rad'],.20)
            if not c['checks']['row_share']:
                failed.append(key)
            kind = c['frame_audit']['kind']
            self.assertIn(kind,('paired','duplicate'))
            if kind=='duplicate':
                repeated.append(key)
            self.assertEqual(c['frame_count']-c['sample_count'],int(kind=='duplicate'))
            differences.extend(c['label_differences'])
        self.assertEqual(set(failed),{(120,1,'original'),(120,1,'retained')})
        self.assertEqual(set(repeated),{(60,0,'retained'),(60,1,'retained')})
        self.assertEqual(len(differences),14)
        self.assertTrue(all(d['frame'][1]==d['sensor'][1] for d in differences))
        retained = self.rows[120,1,'retained']['case']['support']['minimum_share']
        self.assertAlmostEqual(retained,.08599993636610294)
        self.assertGreater(retained,self.rows[120,1,'original']['case']['support']['minimum_share'])
