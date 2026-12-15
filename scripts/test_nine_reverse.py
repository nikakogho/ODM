"""Audit the static reversal and the paired moving records without replaying motion."""
from itertools import product
import unittest

from scripts import nine_reverse as study


class Reverse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.b.read(study.OUTPUT)
        cls.static = cls.data['static']
        cls.rows = cls.data['rows']
        cls.controls = study.b.read(study.prior.OUTPUT)['rows']
        cls.starts = study.b.read('project/nine-preload.json')['rows']

    def test_grid_and_sources(self):
        self.assertEqual(self.data['sources'], study.sources())
        self.assertIsNone(self.data['physicalFit'])
        self.assertIsNone(self.data['pricedDrive'])
        self.assertEqual((self.static['kg'], self.static['shape'], self.static['steps'],
                          self.static['friction']), (60, 'short', 200, .3))
        self.assertCountEqual([r['case'] for r in self.static['cases']], ('control', 'revised'))
        self.assertCountEqual([(r['case'], r['dt'], r['method']) for r in self.rows],
                              product(('control', 'revised'), (.00025, .0005), ('pitch', 'exact')))

    def test_static_reference(self):
        for case in self.static['cases']:
            outgoing, full = case['rows']
            reverse = case['reverseFromFull']
            self.assertEqual((outgoing['index'], full['index'], reverse['index']), (199, 200, 199))
            self.assertAlmostEqual(full['paidMm'], 1000*case['matchM'])
            self.assertFalse(full['stationaryReading'])
            self.assertEqual(full['targetStop'], 'No stationary contact')
            self.assertTrue(reverse['stationaryReading'])
            self.assertIsNone(reverse['targetStop'])
            self.assertIsNotNone(reverse['finalEstimateMm'])
            for sample in (outgoing, full, reverse):
                share = sample['index']/200
                self.assertEqual(sample['lineShare'], share)
                self.assertAlmostEqual(sample['loadN'], (60 + case['gearKg'])*9.80665*(1-share))
                self.assertAlmostEqual(sample['frictionLimitN'], .3*sample['loadN'])
                self.assertAlmostEqual(sample['changeFromMatchMm'], sample['paidMm']-full['paidMm'])
                self.assertEqual(sample['stationaryReading'],
                                 sample['slipStep'] == 'stick' and sample['loadN'] > 0)
                self.assertEqual([x['stepDeg'] for x in sample['inversion']], [.01, .005])
                for inv in sample['inversion']:
                    self.assertEqual(len(inv['positionErrorMm']), inv['feasible'])
                    self.assertLessEqual(inv['feasible'], inv['roots'])
                    if inv['uniqueWithWall']:
                        self.assertEqual(inv['feasible'], 1)

    def test_paired_approaches(self):
        for ref in self.controls:
            key = ref['case'], ref['dt']
            pair = {r['method']: r for r in self.rows if (r['case'], r['dt']) == key}
            static, = [r for r in self.static['cases'] if r['case'] == ref['case']]
            for r in pair.values():
                self.assertEqual(r['job'], [60, 'short', ref['dt'], 1.9])
                for field in ('ascentHash', 'gearKg', 'matchM'):
                    self.assertEqual(r[field], ref[field])
                self.assertEqual(r['gearKg'], static['gearKg'])
                self.assertEqual(r['matchM'], static['matchM'])
                self.assertAlmostEqual(1000*r['referenceM'], static['reverseFromFull']['paidMm'])
            pitch, exact = pair['pitch'], pair['exact']
            for name in ('mode', 'paidMm', 'pullN', 'loadN', 'pivot', 'location', 'roots'):
                self.assertEqual(pitch['observed'].get(name), exact['observed'].get(name))
            def prefix(r):
                return [event for event in r['events'] if event['s'] <= 22]
            self.assertEqual(prefix(pitch), prefix(exact))
            if pitch['trip'] and exact['trip']:
                def samples(r):
                    return [x for x in r['trip']['trace'] if x['s'] <= 22]
                self.assertEqual(samples(pitch), samples(exact))

    def test_reading_and_stop(self):
        for r in self.rows:
            obs = r['observed']
            if not obs:
                self.assertTrue(r['trip']['stop'])
                self.assertLessEqual(r['trip']['end'], 22)
                continue
            mode = [e['mode'] for e in r['events'] if e['s'] <= 22][-1]
            self.assertEqual(obs['mode'], mode)
            failure = None
            if mode != 'stick' or obs['loadN'] <= 0:
                failure = 'No stationary contact'
            else:
                good = [q for q in obs['roots'] if not q['reasons']]
                if r['method'] == 'pitch' and (len(good) != 1 or good[0]['wallN'] <= 0):
                    failure = 'No unique position with positive wall pressure'
                else:
                    pos = obs['location'] if r['method'] == 'exact' else good[0]['positionM']
                    self.assertEqual(obs['usedM'], pos)
                    eligible = [q for q in obs['targets'] if not q['reasons']]
                    if len(eligible) != 1:
                        failure = 'No unique final equilibrium'
                    else:
                        self.assertEqual(obs['estimateMm'], eligible[0]['paidMm'])
            self.assertEqual(r.get('noEstimate'), failure)
            if failure:
                self.assertIsNone(r['trip'])
                self.assertNotIn('estimateMm', obs)
                self.assertLessEqual(r['events'][-1]['s'], 22)
            else:
                self.assertIsNotNone(r['trip'])

    def test_recorded_samples(self):
        for r in self.rows:
            dt, trip = r['dt'], r['trip']
            end = trip['end'] if trip else 22
            events = r['events']
            self.assertEqual(events[0]['s'], 0.)
            self.assertLessEqual(events[-1]['s'], end)
            for a, b in zip(events, events[1:]):
                self.assertLess(a['s'], b['s'])
                self.assertNotEqual(a['mode'], b['mode'])
            if not trip:
                continue
            self.assertEqual(trip['prefixChecked'], 481)
            self.assertEqual(trip['gearKg'], r['gearKg'])
            self.assertEqual(trip['method'], r['method'])
            self.assertEqual(events, [{k: e[k] for k in ('s', 'mode', 'loadN')} for e in trip['events']])
            start, = [x for x in self.starts if x['gearKg'] == r['gearKg']]
            self.assertAlmostEqual(trip['initialLoadN'], start['groundN'], places=6)
            points = trip['trace']
            self.assertEqual(points[0]['loadN'], trip['initialLoadN'])
            self.assertLessEqual(points[-1]['s'], end)
            for i, sample in enumerate(points[:-1]):
                self.assertAlmostEqual(sample['s'], i/10)
            if end > 22:
                self.assertEqual(points[220]['s'], 22.)
                for field in ('loadN', 'pullN'):
                    self.assertEqual(points[220][field], r['observed'][field])
            if trip['stop']:
                self.assertLessEqual(end, 24.)
                continue
            self.assertEqual((end, len(points), points[-1]['s']), (24., 241, 24.))
            self.assertEqual(trip['pause']['count'], 1 + round(1/dt))
            self.assertAlmostEqual(trip['weightN'], (60 + r['gearKg'])*9.80665)
            self.assertLessEqual(trip['stats']['minHoldLoadN'], points[-1]['loadN'])
            self.assertGreaterEqual(trip['stats']['maxHoldLoadN'], points[-1]['loadN'])
