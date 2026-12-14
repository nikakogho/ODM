"""Independent offline checks on the virtual cruise speed comparison."""
from hashlib import sha256
from itertools import product
import unittest

from scripts import approach_disturbance as d

a,study = d.a,d.study
read = study.ledger.read


class Approach(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.quiet = read(a.OUTPUT)
        cls.other = read(d.OUTPUT)
        cls.rows = {(r['kg'],r['dt'],r['scale']):r for r in cls.quiet['rows']}

    def test_source_and_grid(self):
        hashes,grid,_ = a.inputs()
        self.assertEqual(hashes,self.quiet['hashes'])
        self.assertEqual(len(grid),8)
        self.assertEqual(self.quiet['protocol'],a.PLAN)
        self.assertEqual(self.other['protocol'],d.PLAN)
        for filename,digest in self.other['hashes'].items():
            self.assertEqual(sha256((a.ROOT/filename).read_bytes()).hexdigest(),digest)
        self.assertEqual(len(self.quiet['rows']),8)
        self.assertEqual(len(self.other['rows']),8)
        self.assertEqual(set(self.rows),set(product((60,120),(.0005,.00025),(1,.9))))
        self.assertEqual({(r['kg'],r['dt'],r['sign']) for r in self.other['rows']},
                         set(product((60,120),(.0005,.00025),(-1,1))))

    def test_control_reproduction_and_single_change(self):
        archive = read(study.OUTPUT)['rows']
        fine = read(a.archive.OUTPUT)['rows']
        for (kg,dt,ratio),r in self.rows.items():
            baseline = self.rows[kg,dt,1.]
            prior, = [v for v in archive if (v['kg'],v['dt'],v['sign'],v['lower'])==(kg,dt,0,.4)]
            self.assertEqual(r['request'],.15*ratio)
            self.assertEqual(max(sample[3] for sample in r['trace']),r['request'])
            self.assertEqual(r['target'],.5)
            self.assertEqual(r['duration'],14)
            self.assertTrue(r['onlySpeedChanged'] and r['matchedEquilibrium'])
            for k in ('input_hash','setting','initialization_hash','masses'):
                self.assertEqual(r[k],prior[k])
            if ratio==1:
                for k in ('frames_hash','trajectory_hash','support','mission_checks'):
                    self.assertEqual(r[k],prior[k])
                if dt==.00025:
                    check, = [v for v in fine if (v['kg'],v['sign'],v['lower'])==(kg,0,.4)]
                    self.assertEqual(check['maximum'],r['maximum'])
            else:
                self.assertNotEqual(baseline['trajectory_hash'],r['trajectory_hash'])
                self.assertLess(r['settle'][2],baseline['settle'][2])
                self.assertLess(r['maximum'],baseline['maximum'])
            self.assertEqual(len(r['trace']),251)
            self.assertEqual(max(r['trace'],key=lambda v:v[1]),r['sampledPeak'])
            self.assertLessEqual(abs(r['sampledPeak'][1]-r['maximum']),.0001)
            self.assertEqual(r['settle'],next(v for v in r['trace'] if v[3]==0))
            self.assertAlmostEqual(r['settle'][0]-r['previous'][0],.02)
            self.assertLess(r['settle'][0],r['sampledPeak'][0])

    def test_disturbances(self):
        for r in self.other['rows']:
            quiet = self.rows[r['kg'],r['dt'],.9]
            self.assertEqual(r['scale'],.9)
            self.assertEqual(r['lower'],.4)
            for k in ('input_hash','initialization_hash','setting','masses','target','request','duration'):
                self.assertEqual(quiet[k],r[k])
            self.assertTrue(r['onlySpeedChanged'])
            self.assertNotEqual(quiet['trajectory_hash'],r['trajectory_hash'])
            self.assertEqual(r['prefix'],r['quietPrefix'])
            self.assertEqual(r['prefix']['count'],76)

    def test_outcomes(self):
        for data,axis in ((self.quiet,'scale'),(self.other,'sign')):
            for r in data['rows']:
                self.assertTrue(all(r['audit'].values()),r['audit'])
                self.assertIsNone(r['failure'])
                self.assertTrue(r['execution_completed'] and r['numerical'])
                self.assertEqual(r['fault_code'],'NONE')
                self.assertTrue(r['checks']['row_share'])
                self.assertGreaterEqual(r['support']['minimum_share'],.1)
                self.assertEqual(r['support']['loss_evaluations'],[0,0])
                self.assertLess(r['end'][0],r['duration'])
                self.assertLessEqual(abs(r['final']-.5),.01)
                self.assertEqual(r['mission_checks']['overshoot'],r['maximum']<=.575)
                expected = r['scale']==.9 or r['kg']==120
                self.assertEqual(r['checks']['mission'],expected)
                self.assertEqual(all(r['mission_checks'].values()),expected)
            self.assertEqual(len(data['pairs']),4)
            for pair in data['pairs']:
                self.assertTrue(pair['agreement'] and all(pair['checks'].values()))
                x,y = [r for r in data['rows'] if r[axis]==pair[axis] and r['kg']==pair['kg']]
                self.assertEqual([x['dt'],y['dt']],[.0005,.00025])
                self.assertEqual(x['request'],y['request'])
                self.assertEqual(pair['both_missions_passed'],x['checks']['mission'] and y['checks']['mission'])
                self.assertEqual(pair['rise_difference_m'],abs(x['final']-y['final']))
                self.assertEqual(pair['peak_difference_n'],abs(x['peakTension']-y['peakTension']))
                self.assertLessEqual(pair['rise_difference_m'],.002)
                self.assertLessEqual(pair['peak_difference_n'],2)
