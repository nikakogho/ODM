"""Offline seven-mass verification, independent of local integration checkpoints."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
import unittest

from scripts import approach_results as report

run = report.run


class Grid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = [run.read(p)['rows'] for p in report.FILES[:3]]
        cls.all = report.assemble(*cls.docs)
        cls.middle = run.read(run.OUTPUT)
        cls.results = run.read(report.OUTPUT)
        cls.hashes,cls.grid,cls.inputs = run.inputs()
        cls.inputs.update(run.a.inputs()[2])

    def test_sources_and_scope(self):
        self.assertEqual(report.report(),self.results)
        self.assertEqual(run.PLAN,self.middle['protocol'])
        self.assertEqual(self.middle['hashes'],self.hashes)
        self.assertEqual(len(self.middle['rows']),30)
        self.assertEqual(len(self.grid),30)
        self.assertEqual(len(self.all),42)
        self.assertEqual(len(self.results['rows']),21)
        self.assertEqual(set(self.all),set(product(range(60,121,10),(0,1,-1),(.0005,.00025))))
        for name,digest in self.hashes.items():
            self.assertEqual(sha256((run.ROOT/name).read_bytes()).hexdigest(),digest)

    def test_conditional_spans(self):
        spans = self.results['spans']
        for part,group in spans.items():
            radii = self.inputs[60]['body'][part+'_radius_gyration_m']
            self.assertEqual(group['radiusM'],radii)
            for i,k in enumerate(radii):
                self.assertAlmostEqual(k*k,sum((d/2000)**2
                    for j,d in enumerate(group['minimumSpanMm']) if i!=j))
        self.assertGreater(spans['lower']['minimumSpanMm'][0],620)
        self.assertTrue(420<spans['upper']['minimumSpanMm'][0]<620)
        with self.assertRaises(ValueError):
            report.envelope({'lower_radius_gyration_m':[3,1,1]})

    def test_identity(self):
        for (kg,sign,dt),r in self.all.items():
            cfg = deepcopy(self.inputs[kg])
            cfg['equipment'].update(mass_kg=40,lower_fraction=.4)
            cfg['person']['lower_fraction'] = .55
            self.assertEqual(run.a.b.digest(cfg),r['input_hash'])
            self.assertEqual(r['request'],.15*.9)
            self.assertEqual(r['target'],.5)
            self.assertEqual(r['duration'],14)
            self.assertTrue(r['onlySpeedChanged'])
            self.assertAlmostEqual(r['masses']['lower_mass_kg'],kg*.55+16)
            self.assertAlmostEqual(r['masses']['upper_mass_kg'],kg*.45+24)
            self.assertTrue(all(r['audit'].values()))
            if kg not in (60,120):
                self.assertEqual(r['observed'],r['request'])
                self.assertEqual(r['prefix']['count'],76)
                self.assertEqual(r['prefix'],self.all[kg,0,dt]['prefix'])
            control = self.all[kg,0,dt]
            for key in ('setting','initialization_hash','input_hash'):
                self.assertEqual(control[key],r[key])
            if sign:
                self.assertNotEqual(control['trajectory_hash'],r['trajectory_hash'])

    def test_agreement_and_outcomes(self):
        for row in self.results['rows']:
            kg,sign = row['kg'],row['sign']
            x,y = [self.all[kg,sign,dt] for dt in (.0005,.00025)]
            self.assertEqual(x['setting'],y['setting'])
            self.assertEqual(x['initialization_hash'],y['initialization_hash'])
            self.assertEqual(x['mission_checks'],y['mission_checks'])
            self.assertEqual(row['peakM'],max(x['maximum'],y['maximum']))
            self.assertEqual(row['share'],min(x['support']['minimum_share'],y['support']['minimum_share']))
            self.assertEqual(row['riseDeltaM'],abs(x['final']-y['final']))
            self.assertEqual(row['tensionDeltaN'],abs(x['peakTension']-y['peakTension']))
            self.assertLessEqual(row['riseDeltaM'],.002)
            self.assertLessEqual(row['tensionDeltaN'],2)
            for r in (x,y):
                self.assertTrue(r['execution_completed'] and r['numerical'])
                self.assertIsNone(r['failure'])
                self.assertEqual(r['mission_checks']['overshoot'],r['maximum']<=.575)
                self.assertEqual(r['checks']['row_share'],r['support']['minimum_share']>=.1)
                self.assertEqual(r['checks']['mission'],all(r['mission_checks'].values()))
            self.assertTrue(all(row['checks'].values()))
            self.assertEqual(row['passed'],all(all(r['mission_checks'].values()) and
                all(v for k,v in r['checks'].items() if k!='matched_start') for r in (x,y)))

    def test_worst_by_mass(self):
        self.assertEqual([r['kg'] for r in self.results['byMass']],list(range(60,121,10)))
        for summary in self.results['byMass']:
            group = [r for (kg,_,_),r in self.all.items() if kg==summary['kg']]
            self.assertEqual(len(group),6)
            self.assertEqual(summary['peakM'],max(r['maximum'] for r in group))
            self.assertEqual(summary['share'],min(r['support']['minimum_share'] for r in group))
            self.assertEqual(summary['finalErrorM'],max(abs(r['final']-.5) for r in group))
            self.assertEqual(summary['passed'],sum(r['passed'] for r in self.results['rows']
                                                     if r['kg']==summary['kg']))

    def test_refuse_incomplete_or_inconsistent_data(self):
        quiet,signed,rows = self.docs
        for invalid in (rows[:-1], rows+[rows[0]]):
            with self.assertRaises(ValueError):
                report.assemble(quiet,signed,invalid)
        for k,v in [('request',.15),('setting','other'),('observed',.15)]:
            altered = deepcopy(rows)
            altered[0][k] = v
            with self.assertRaises(ValueError):
                report.assemble(quiet,signed,altered)
        x,y = [deepcopy(self.all[60,0,dt]) for dt in (.0005,.00025)]
        y['peakTension'] = x['peakTension']+2.01
        self.assertFalse(report.compare(60,0,[x,y])['passed'])
