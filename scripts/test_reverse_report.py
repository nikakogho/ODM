"""Offline acceptance and provenance checks for the three signed comparisons."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from scripts import reverse_report as study
from scripts import carried_middle as middle

run = study.replay
ROOT = run.SOURCE.parent
FILES = ('carried-reverse.json', 'carried-light.json')


class FailurePaths(unittest.TestCase):
    def test_missing_and_incomplete_slots_survive(self):
        key = (.45, .00025, -1)
        row = study.summarize(key, {key: dict(error='Missing result')}, {}, {})
        self.assertFalse(row['execution_completed'])
        self.assertEqual(row['failure'], 'Missing result')
        stub = dict(kg=120, equipment_kg=62, dt_s=key[1], sign=-1, setting_hash='x', elapsed_wall_s=1,
                    case=dict(execution_completed=False, failure='stopped'))
        payload = dict(row=stub, compact=dict(summary=dict(maximum_tension_n=None)), sampled={})
        other = study.summarize(key, {key: payload}, {}, {})
        self.assertEqual(other['failure'], 'stopped')
        self.assertIsNone(other['support'])
        self.assertFalse(study.pair([row, other], [None, None])['agreement'])

    def test_sampled_minima_keep_zeros_separate(self):
        result = run.sampled_minima([(0, 0, 0), (1, 1, 4), (2, 3, 1)])
        self.assertEqual(result['zero_total'], 1)
        self.assertEqual(result['lower'], dict(share=.2, t_s=1))
        self.assertEqual(result['upper'], dict(share=.25, t_s=2))
        self.assertNotIn('lower', run.sampled_minima([(0, 0, 0)]))

    def test_signed_moment_and_impulse_must_match(self):
        reverse = next(r for r in json.loads((ROOT/FILES[0]).read_bytes())['rows'] if r['sign'] == -1)
        self.assertTrue(study.signed_exposure(reverse))
        for key in ('amplitude_Nm', 'impulse_Nms'):
            changed = deepcopy(reverse)
            changed['exposure'][key] *= -1
            self.assertFalse(study.signed_exposure(changed))


class Receipts(unittest.TestCase):
    def check_receipt(self, filename, plan):
        report = json.loads((ROOT/filename).read_bytes())
        self.assertEqual(plan, report['protocol'])
        if plan['person_kg'] == 110:
            self.assertEqual(report['sources'], middle.files())
            prior = {}
        else:
            for name, path in [('collector', Path(run.__file__)), ('reducer', Path(study.__file__)),
                               ('split', run.SOURCE), ('reference', run.split.BASE), ('balance', run.peak.step.RECEIPT)]:
                self.assertEqual(report[name+'_sha256'], sha256(path.read_bytes()).hexdigest())
            prior = study.archive(plan['person_kg'])
        rows = {(r['lower'], r['dt_s'], r['sign']): r for r in report['rows']}
        self.assertEqual(len(report['rows']), plan['max_cases'])
        self.assertEqual(set(rows), {(f, t, s) for f in plan['lower'] for t in plan['steps_s'] for s in plan['signs']})
        for (f, dt, sign), r in rows.items():
            self.assertEqual((r['kg'], r['equipment_kg']), (plan['person_kg'], 62.14300191))
            self.assertAlmostEqual(r['masses']['total_mass_kg'], r['kg']+r['equipment_kg'])
            self.assertAlmostEqual(r['masses']['lower_mass_kg'], .55*r['kg']+f*r['equipment_kg'])
            self.assertTrue(r['execution_completed'] and r['numerical'] and all(r['numerical_gates'].values()))
            self.assertTrue(all(r['audit'].values()))
            self.assertLess(r['elapsed_wall_s'], plan['case_limit_s'])
            self.assertTrue(study.signed_exposure(r))
            self.assertTrue(study.check_start(r, rows[f, dt, 0]))
            self.assertEqual(r['prefix'], rows[f, dt, 0]['prefix'])
            self.assertEqual(r['prefix']['count'], 76)
            self.assertEqual(r['checks']['row_share'], r['support']['minimum_share'] >= plan['min_share'])
            self.assertEqual(r['sampled']['count'], r['sample_count'])
            self.assertEqual(r['sampled']['zero_total'], 0)
            self.assertEqual(r['frame_count']-r['sample_count'], int(r['recording']=='duplicate'))
            self.assertLessEqual(r['support']['minimum_share'],
                                 min(r['sampled'][k]['share'] for k in ('lower', 'upper'))+1e-7)
            if (f, dt, sign) in prior:
                self.assertTrue(study.same_as_archive(r, prior[f, dt, sign]))
            if (f, dt, 1) in prior:
                self.assertTrue(study.check_start(r, prior[f, dt, 1]))
        self.assertEqual(len(report['pairs']), len(rows)//2)
        for pair in report['pairs']:
            a, b = [rows[pair['lower'], dt, pair['sign']] for dt in plan['steps_s']]
            self.assertTrue(study.check_start(a, b) and pair['same_start'])
            self.assertTrue(pair['agreement'] and all(pair['checks'].values()))
            self.assertEqual(pair['share_difference'], abs(a['support']['minimum_share']-b['support']['minimum_share']))
            self.assertEqual(pair['meets_share_at_both'], a['checks']['row_share'] and b['checks']['row_share'])
            self.assertEqual(pair['peak_difference_n'], abs(a['maximum_tension_n']-b['maximum_tension_n']))
            self.assertEqual(pair['rise_difference_m'], abs(a['achieved_rise_m']-b['achieved_rise_m']))
        return rows

    def test_heavy(self):
        table = self.check_receipt(FILES[0], run.PLAN)
        for dt in run.PLAN['steps_s']:
            low, mid, high = [table[f, dt, -1]['support']['minimum_share'] for f in run.PLAN['lower']]
            self.assertTrue(.1 < low < high < mid)

    def test_middle(self):
        table = self.check_receipt('carried-middle.json', middle.PLAN)
        for (f, dt, sign), row in table.items():
            self.assertEqual(row['checks']['row_share'], (f, sign) != (.40, 1))
            repeated = sign == -1 and dt == .00025 and f in (.4, .45)
            self.assertEqual(row['recording'], 'duplicate' if repeated else 'paired')
            self.assertEqual([round(d['t'], 2) for d in row['label_differences']],
                             [1.1] if repeated else [1.1, 9.04])

    def test_light(self):
        table = self.check_receipt(FILES[1], run.ENDPOINT)
        for dt in run.ENDPOINT['steps_s']:
            for f in run.ENDPOINT['lower']:
                reverse = table[f, dt, -1]['support']['minimum_share']
                self.assertTrue(.1 < reverse < min(table[f, dt, s]['support']['minimum_share'] for s in (0, 1)))
                for sign in run.ENDPOINT['signs']:
                    self.assertEqual(table[f, dt, sign]['recording'], 'paired' if dt == .00025 else 'duplicate')
