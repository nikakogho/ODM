"""Independent checks of paired membership, aggregation and privacy."""
import json
import unittest
from unittest.mock import patch

from scripts import rig_coverage as c


def sample(*flags):
    return dict(flags={k: k in flags or (k == 'any' and bool(flags)) for k in c.FLAGS},
                hits=[], growth=0, shortening=0, drift=0)


class Controls(unittest.TestCase):
    def test_any_flag_includes_opposite_and_collapses_multiple_conditions(self):
        events = [dict(standing=sample('opposite'), rightStep=sample('body', 'band')),
                  dict(standing=sample('bandFold'), rightStep=sample()),
                  dict(standing=sample(), rightStep=sample('degenerate'))]
        rows = events + [dict(standing=sample(), rightStep=sample())]*27
        result = c.summarize(rows)
        self.assertEqual(result['paired'], dict(standingOnly=1, stepOnly=1, both=1, neither=27, either=3))
        with self.assertRaisesRegex(ValueError, 'too small'):
            c.summarize(rows[:29])
        events[0]['standing']['flags']['any'] = False
        with self.assertRaisesRegex(ValueError, 'Union mismatch'):
            c.summarize(rows)

    def test_subprocess_only_gets_dimensions(self):
        r = {**dict.fromkeys(c.rig.MM, 1), 'mass': 820, 'label': 'forbidden', 'id': 'unused'}
        with patch.object(c.subprocess, 'run') as run:
            run.return_value.returncode = 0
            run.return_value.stdout = '[{}]'
            c.batch([r])
            self.assertEqual(json.loads(run.call_args.kwargs['input']), [dict.fromkeys(c.rig.MM, 1)])

    def test_mass_partition_includes_endpoints(self):
        self.assertEqual([v for lo,hi in c.BANDS for v in range(lo,hi+1)], list(range(600,1201)))


class Saved(unittest.TestCase):
    def test_totals_groups_and_pose_controls(self):
        data = json.loads((c.rig.PROJECT/'rig-coverage.json').read_bytes())
        self.assertEqual(data['poses'], ['stand','right-step'])
        self.assertEqual(data['direction'], -1)
        self.assertEqual(data['sample_n'], 5428)
        self.assertEqual(data['typical']['middleHeight']['n'], 1114)
        self.assertEqual(data['typical']['near80']['n'], 300)
        total = data['overall']
        self.assertEqual(total['n'], sum(row['n'] for row in data['byMass']))
        for row in [total, *data['byMass'], *data['typical'].values()]:
            self.assertGreaterEqual(row['n'], 30)
            p = row['paired']
            self.assertEqual(p['either'] + p['neither'], row['n'])
            self.assertEqual(p['standingOnly'] + p['stepOnly'] + p['both'], p['either'])
            self.assertEqual(p['standingOnly'] + p['both'], row['standing']['counts']['any'])
            self.assertEqual(p['stepOnly'] + p['both'], row['rightStep']['counts']['any'])
            self.assertEqual(row['standing']['edges']['growth']['max'], 0)
            self.assertEqual(row['standing']['edges']['shortening']['max'], 0)
            self.assertGreater(row['rightStep']['edges']['growth']['median'], 0)
        for phase in ('standing', 'rightStep'):
            for flag in c.FLAGS:
                self.assertEqual(total[phase]['counts'][flag],
                                 sum(r[phase]['counts'][flag] for r in data['byMass']))
            for name, count in total[phase]['parts'].items():
                self.assertEqual(count, sum(r[phase]['parts'].get(name,0) for r in data['byMass']))
