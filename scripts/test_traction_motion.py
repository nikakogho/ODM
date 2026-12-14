"""Audit saved virtual endpoints, control matching and time step convergence."""
from itertools import product
import unittest

from scripts import traction_motion as study, traction_peak as peak


class Motion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.ledger.read(study.OUTPUT)
        cls.hashes,cls.grid,cls.base = study.inputs()
        cls.index = {(r['kg'],r['lower'],r['sign'],r['dt']):r for r in cls.data['rows']}

    def test_sources_and_inputs(self):
        self.assertEqual(self.data['hashes'],self.hashes)
        self.assertEqual(self.data['protocol'],study.PLAN)
        self.assertEqual(len(self.data['rows']),24)
        self.assertEqual(set(self.index),set(product((60,120),(.4,.5),(0,1,-1),(.0005,.00025))))
        for (kg,f,sign,dt),row in self.index.items():
            self.assertEqual(row['equipment'],40)
            self.assertAlmostEqual(row['masses']['total_mass_kg'],kg+40)
            self.assertAlmostEqual(row['masses']['lower_mass_kg'],kg*.55+f*40)
            self.assertAlmostEqual(row['masses']['upper_mass_kg'],kg*.45+(1-f)*40)
            cfg = study.primary.configuration(self.base[kg],40)
            cfg['equipment']['lower_fraction'] = f
            self.assertEqual(study.primary.b.digest(cfg),row['input_hash'])
            self.assertTrue(all(row['audit'].values()),(kg,f,sign,dt,row['audit']))
            control = self.index[kg,f,0,dt]
            for name in ('setting','input_hash','initialization_hash','prefix'):
                self.assertEqual(row[name],control[name])
            self.assertEqual(row['prefix']['count'],76)
            if sign:
                self.assertNotEqual(row['trajectory_hash'],control['trajectory_hash'])

    def test_separate_contact_and_motion_outcomes(self):
        for row in self.data['rows']:
            kg = row['kg']
            self.assertTrue(row['execution_completed'] and row['numerical'])
            self.assertEqual(row['fault_code'],'NONE')
            self.assertIsNone(row['failure'])
            self.assertEqual(row['support']['loss_evaluations'],[0,0])
            self.assertTrue(row['checks']['row_share'])
            self.assertGreaterEqual(row['support']['minimum_share'],.1)
            self.assertFalse(row['checks']['matched_start'])
            self.assertEqual(row['checks']['mission'],kg==120)
            self.assertEqual([k for k,v in row['mission_checks'].items() if not v],
                             ['overshoot'] if kg==60 else [])
            self.assertLessEqual(abs(row['achieved_rise_m']-.5),.01)
            self.assertEqual(len(row['label_differences']),2 if kg==60 else 1)

    def test_exact_peak_replays(self):
        report = study.ledger.read(peak.OUTPUT)
        hashes,_,previous = peak.sources()
        self.assertEqual(report['hashes'],hashes)
        self.assertEqual(report['limit'],.575)
        for r,old in zip(report['rows'],previous,strict=True):
            for k in ('kg','lower','sign','dt','setting','input_hash','initialization_hash',
                      'trajectory_hash','frames_hash','mission_checks','achieved_rise_m','support'):
                self.assertEqual(r[k],old[k])
            self.assertEqual(r['target'],.5)
            self.assertEqual(r['maximum']<=report['limit'],old['mission_checks']['overshoot'])
            self.assertGreaterEqual(r['maximum'],r['sampledPeak']-1e-9)
            self.assertGreater(r['sampledPeak'],r['achieved_rise_m'])
            self.assertGreater(r['sampledTime'],1.5)

    def test_resolution(self):
        pairs = self.data['pairs']
        self.assertEqual(len(pairs),12)
        keys = {(p['kg'],p['lower'],p['sign']) for p in pairs}
        self.assertEqual(keys,set(product((60,120),(.4,.5),(0,1,-1))))
        for p in pairs:
            a,b = [self.index[p['kg'],p['lower'],p['sign'],dt] for dt in (.0005,.00025)]
            for k in ('input_hash','initialization_hash','setting','terminal_state','fault_code'):
                self.assertEqual(a[k],b[k])
            self.assertEqual(p['rise_difference_m'],abs(a['achieved_rise_m']-b['achieved_rise_m']))
            self.assertEqual(p['peak_difference_n'],abs(a['maximum_tension_n']-b['maximum_tension_n']))
            self.assertEqual(p['meetsShare'],all(r['support']['minimum_share']>=.1 for r in (a,b)))
            self.assertEqual(p['agreement'],all(p['checks'].values()))
            self.assertTrue(p['agreement'],p)
            self.assertLessEqual(p['rise_difference_m'],.002)
            self.assertLessEqual(p['peak_difference_n'],2)
            self.assertEqual(a['checks']['row_share'],b['checks']['row_share'])
