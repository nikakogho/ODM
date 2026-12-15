"""Check the reference sweep against prior returns without rerunning the solver."""
from itertools import product
import unittest

from scripts import nine_near_cases as cases, nine_near_summary as summary


def controls():
    archive = cases.b.read(cases.previous.OUTPUT)
    return {(r['case'], r['dt']): r for r in archive['rows'] if r['method'] == 'pitch'}


class ReferenceSummary(unittest.TestCase):
    def test_archived_controls(self):
        expected = {('control', .00025): (33.75, 91.08), ('control', .0005): (32., 91.07),
                    ('revised', .00025): (33., 88.14), ('revised', .0005): (32.5, 88.20)}
        prior = controls()
        self.assertEqual(prior.keys(), expected.keys())
        for key, record in prior.items():
            s = summary.summarize(record)
            trip = record['trip']
            self.assertEqual(s['stage'], 'complete')
            self.assertEqual(len(s['gaps']), 2)
            self.assertEqual((s['freeMs'], round(s['lowPercent'], 2)), expected[key])
            initial = record['events'][0]['loadN']
            self.assertAlmostEqual(s['finalPercent'], 100*trip['trace'][-1]['loadN']/initial)
            for field, key in [('lowPercent', 'minHoldLoadN'), ('highPercent', 'maxHoldLoadN')]:
                self.assertAlmostEqual(s[field], 100*trip['stats'][key]/initial)
            self.assertTrue(.006 < s['paidErrorMm'] < .0061)

    def test_stop_preserves_partial_gap(self):
        # Synthetic interrupted histories exercise failures even if all neighbours finish.
        events = [dict(s=t, mode=m) for t, m in
                  [(0., 'stick'), (1., 'free'), (21., 'slide'), (21.995, 'free')]]
        record = dict(events=events, dt=.0005, referenceM=3.2, observed={}, trip=None)
        rejected = dict(record, noEstimate='No stationary contact',
                        observed=dict(mode='free', loadN=0., paidMm=3199.99))
        before = dict(record, trip=dict(stop='Floor solve returned 2 modes', end=21.998,
                                        stats=dict(maxRiseMm=506.)))
        for run, stage, free in [(rejected, 'reading', 5.), (before, 'before reading', 3.)]:
            s = summary.summarize(run)
            self.assertEqual((s['stage'], s['firstS'], s['freeMs']), (stage, 21., free))
            self.assertTrue(s['stop'])
            for field in ('lowPercent', 'highPercent', 'finalPercent'):
                self.assertIsNone(s[field])
        self.assertAlmostEqual(summary.summarize(rejected)['paidErrorMm'], -.01)
        with self.assertRaises(ValueError):
            summary.summarize(dict(rejected, events=events[:-1]))


class NearbyReturns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts import nine_near as study
        cls.data = cases.b.read('project/nine-near.json')
        cls.rows = cls.data['rows']
        cls.pin = study.sources()
        cls.prior = controls()

    def test_sweep(self):
        self.assertEqual(self.data['sources'], self.pin)
        self.assertEqual((self.data['kg'], self.data['shape']), (60, 'short'))
        for key in ('pricedDrive', 'physicalFit', 'precisionRequired', 'rangeValidated'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([(r['case'], r['dt'], r['k']) for r in self.rows],
                              product(('control', 'revised'), (.00025, .0005), range(1, 5)))
        targets = {}
        for row in self.rows:
            case, dt, k = row['case'], row['dt'], row['k']
            old = self.prior[case, dt]
            self.assertEqual(row['gearKg'], old['gearKg'])
            self.assertRegex(row['rawHash'], r'^[0-9a-f]{64}$')
            target = row['target']
            self.assertEqual(target, targets.setdefault((case, k), target))
            self.assertEqual(target['k'], k)
            self.assertEqual(target['matchM'], old['matchM'])
            self.assertAlmostEqual(target['lineShare'], 1-k/400)
            self.assertAlmostEqual(target['groundN'], (60+old['gearKg'])*9.80665*k/400)
            self.assertAlmostEqual(target['deltaMm'], 1000*(target['referenceM'] - old['matchM']))
            self.assertEqual([e for e in row['events'] if e['s'] <= 20.5],
                             [e for e in old['events'] if e['s'] <= 20.5])
            if k == 2:
                self.assertEqual(target['referenceM'], old['referenceM'])
                self.assertEqual(row['events'], old['events'])
                self.assertEqual(row['reading'], old['observed'])
                self.assertEqual(row['summary'], summary.summarize(old))
        for case in ('control', 'revised'):
            values = [targets[case, k]['deltaMm'] for k in range(1, 5)]
            self.assertTrue(all(.013 < y-x < .015 for x, y in zip([0.] + values, values)))

    def test_zero_change_stops(self):
        previous = cases.b.read(cases.previous.prior.OUTPUT)['rows']
        expected = [dict(case=r['case'], dt=r['dt'], gearKg=r['gearKg'], stop=r['stop'],
                         reading=r['pitch']['observation']) for r in previous]
        self.assertCountEqual(self.data['zero'], expected)
        self.assertEqual(len(self.data['zero']), 4)
        for old in self.data['zero']:
            self.assertEqual(old['stop'], 'No stationary contact')
            self.assertEqual(old['reading']['mode'], 'slide')

    def test_measured_length_and_support(self):
        for row in self.rows:
            obs, s, target = row['reading'], row['summary'], row['target']
            if obs:
                self.assertGreaterEqual(s['endS'], 22)
                self.assertEqual((s['mode'], s['footN']), (obs['mode'], obs['loadN']))
                actual = obs['paidMm'] - 1000*target['matchM']
                self.assertAlmostEqual(s['paidErrorMm'], actual - target['deltaMm'])
                mode = [e['mode'] for e in row['events'] if e['s'] <= 22][-1]
                self.assertEqual(s['mode'], mode)
            else:
                self.assertEqual(s['stage'], 'before reading')
                self.assertIsNone(s['paidErrorMm'])
            if 'usedM' in obs:
                self.assertAlmostEqual(s['positionErrorMm'], 1000*(obs['usedM']-obs['location']))
            if s['stop']:
                self.assertIn(s['stage'], ('before reading', 'reading', 'after reading'))
                for key in ('finalPercent', 'lowPercent', 'highPercent'):
                    self.assertIsNone(s[key])
                if s['stage'] == 'reading':
                    self.assertEqual(s['endS'], 22.)
                    self.assertNotIn('estimateMm', obs)
            else:
                self.assertEqual((s['stage'], s['endS'], s['mode']), ('complete', 24., 'stick'))
                self.assertGreater(s['footN'], 0.)
                self.assertIn('estimateMm', obs)
                self.assertTrue(s['lowPercent'] <= s['finalPercent'] <= s['highPercent'])

    def test_gaps_from_mode_changes(self):
        for row in self.rows:
            dt, events, s = row['dt'], row['events'], row['summary']
            ticks = [round(e['s']/dt) for e in events]
            self.assertEqual(ticks, sorted(set(ticks)))
            self.assertEqual(ticks[0], 0)
            end = round(s['endS']/dt)
            self.assertLessEqual(ticks[-1], end)
            landing = next((i for i,e in enumerate(events) if e['s'] >= 12 and e['mode'] != 'free'), None)
            if landing is None:
                self.assertIsNone(s['firstS'])
                self.assertIsNone(s['freeMs'])
                self.assertIsNone(s['gaps'])
                continue
            self.assertAlmostEqual(s['firstS'], ticks[landing]*dt)
            occupied = set()
            for i in range(landing, len(events)):
                if events[i]['mode'] != 'free':
                    occupied.update(range(ticks[i], ticks[i+1] if i+1 < len(ticks) else end))
            missing = set(range(ticks[landing], end)) - occupied
            self.assertEqual(missing, {t for a,z in s['gaps'] for t in range(a,z)})
            self.assertEqual(sum(z-a for a,z in s['gaps']), len(missing))
            self.assertAlmostEqual(s['freeMs'], 1000*dt*len(missing))
