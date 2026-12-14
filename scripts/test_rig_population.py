"""Check wrap aggregate identities and optionally repeat all scene scores."""
from importlib.util import find_spec
import json
import shutil
import unittest

from scripts import rig_population as p


class WrapPopulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((p.ROOT/'project/rig-population.json').read_bytes())
        cls.prior = json.loads(p.PRIOR.read_bytes())

    def test_clock_and_controls(self):
        data = self.data
        for key in ('counts', 'stride', 'start', 'options', 'recordings'):
            self.assertEqual(data[key], self.prior[key])
        actual = data['byProfile']['middle']
        previous = self.prior['variants']['wrap']
        for field, value in previous['overall']['sampled'].items():
            self.assertEqual(actual[field], value)
        self.assertEqual(actual['regions'], previous['sampledRegions'])
        ids = [r['id'] for r in json.loads((p.ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
        self.assertEqual(list(data['byProfile']), ids)
        self.assertEqual(data['overall']['n'], 8606)
        for profile in data['byProfile'].values():
            self.assertEqual(profile['n'], 662)
        for clip, rows in data['byRecording'].items():
            self.assertEqual(rows['n'], data['counts'][clip]['kept'] * len(ids))

    def test_regions_and_peaks_reconcile(self):
        total = self.data['overall']
        for split in ('byProfile', 'byRecording'):
            groups = list(self.data[split].values())
            for key in ('n', 'bodyOrSelf', 'bodyAndSelf', *p.replay.FLAGS):
                self.assertEqual(total[key], sum(g[key] for g in groups))
            for g in groups:
                self.assertEqual(g['bodyOrSelf'] + g['bodyAndSelf'], g['body'] + g['self'])
                for key in ('body', 'self', 'other', 'drifted'):
                    counts = [r[key] for r in g['regions'].values()]
                    self.assertLessEqual(max(counts), g[key])
                    self.assertGreaterEqual(sum(counts), g[key])
                for key in p.replay.METRICS:
                    peak = g['regions'][g['peaks'][key]['panel']][key]
                    self.assertAlmostEqual(g[key]['max'], peak, delta=1e-5)
            for name, region in total['regions'].items():
                for key in ('body', 'self', 'other', 'drifted'):
                    self.assertEqual(region[key], sum(g['regions'][name][key] for g in groups))
        self.assertEqual((total['body'], total['self'], total['bodyAndSelf']), (227, 65, 0))
        self.assertEqual(total['regions']['L hip']['self'], total['self'])
        self.assertEqual(total['regions']['R front']['body'], 152)

    def test_recurrence_deduplicates_multiple_panels_and_disjoint_builds(self):
        data = dict(a=[dict(body=2, self=1), dict(body=0, self=0)],
                    b=[dict(body=0, self=1), dict(body=0, self=0)])
        result = p.recurrence(data)
        self.assertEqual(result, dict(body=[1, 1, 0], self=[1, 0, 1], bodyOrSelf=[1, 0, 1]))
        for key, hist in self.data['recurrence'].items():
            self.assertEqual(len(hist), 14)
            self.assertEqual(sum(hist), 662)
            self.assertEqual(sum(i*n for i, n in enumerate(hist)), self.data['overall'][key])

    @unittest.skipUnless(find_spec('ezc3d') and shutil.which('node') and all(
        (p.ROOT/'tmp/pose-study'/(k+'.c3d')).is_file() for k in p.replay.rig.source.PLAN['files']),
        'Requires local CMU recordings, Node and ezc3d')
    def test_fresh_run(self):
        def numeric(data):
            return {k: v for k, v in data.items() if k != 'hashes'}
        self.assertEqual(numeric(p.report()), numeric(self.data))


if __name__ == '__main__':
    unittest.main()
