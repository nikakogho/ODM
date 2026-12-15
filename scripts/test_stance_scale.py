"""Check fixed single-pose choices, paired changes and the front-panel bound."""
import json
import subprocess
import unittest

from scripts import stance_scale as study


class StanceScale(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_reproduce(self):
        self.assertEqual(self.data, study.report())
        self.assertIsNone(self.data['fitVerified'])
        self.assertIsNone(self.data['materialStrain'])
        self.assertEqual((self.data['wearerKg'], self.data['gearKg']), (120, 30))

    def test_frozen_scale(self):
        for d in self.data['drawings']:
            for run in d['runs']:
                for key, pose in [('uprightChoice', d['upright']), ('startChoice', run['first'])]:
                    result = run[key]
                    lo, hi = study.bounds(pose)
                    target = result['scale']
                    self.assertAlmostEqual(target-lo, hi-target)
                    for metric, obs in [('upright', d['upright']), ('moving', run['all'])]:
                        error = max(abs(target-x) for x in study.bounds(obs))/target
                        self.assertAlmostEqual(result[metric], 100*error)
                    self.assertEqual(result['combined'], max(result['upright'], result['moving']))
                # A later extreme cannot change either initial choice.
                altered = dict(lo=dict(ratio=.25), hi=dict(ratio=3.))
                probe = study.freeze(run['first'], d['upright'], altered)
                self.assertEqual(probe['scale'], run['startChoice']['scale'])
                self.assertGreater(probe['moving'], run['startChoice']['moving'])

    def test_paired_changes(self):
        self.assertEqual(len(self.data['drawings']), 13)
        self.assertEqual(len(self.data['cases']), 4)
        for c in self.data['cases']:
            self.assertEqual(c['moving']['improved'], 13)
            self.assertEqual(c['upright']['worse'], 13)
            self.assertEqual(c['combined']['improved'], 13)
            self.assertTrue(-2.61 < c['moving']['medianChange'] < -2.59)
            self.assertTrue(3.06 < c['upright']['medianChange'] < 3.1)
        for grid in self.data['grid'].values():
            self.assertEqual(grid['flips'], 0)
            self.assertLess(grid['maxChange'], .00008)

    def test_front_extremes(self):
        edges = json.loads(subprocess.check_output(
            ['node', '-p', "JSON.stringify(require('./scripts/fixed_targets').edges)"], cwd=study.ROOT))
        short, = [d for d in self.data['drawings'] if d['id'] == 'short']
        earlier = study.read(study.entry.OUTPUT)['cases']
        for i, run in enumerate(short['runs']):
            lo, hi = (run['all'][k] for k in ('lo', 'hi'))
            self.assertTrue(all(v['panel'].endswith(' front') for v in (lo, hi)))
            a, b = edges[lo['edge']]
            x, y = edges[hi['edge']]
            self.assertEqual(b-a, 5)
            self.assertEqual(y-x, 1)
            self.assertEqual(x//5, y//5)
            self.assertLessEqual(hi['index'], 120)
            self.assertEqual(lo['index'], 76)
            limit = 100*(hi['ratio']-lo['ratio'])/(hi['ratio']+lo['ratio'])
            self.assertAlmostEqual(limit, earlier[i]['combined']['family']['worst'], places=5)
            self.assertEqual(run['startChoice']['moving'],
                             self.data['cases'][i]['moving']['worstStartChoice'])
