"""Cross-check the moving comparison against static mass and stance records."""
from itertools import product
import unittest

from scripts import nine_weighted as study, nine_weighted_cases as cases


class WeightedReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = cases.b.read('project/nine-weighted.json')
        cls.rows = cls.data['rows']
        cls.initial = cases.b.read('project/nine-preload.json')['rows']

    def test_cases(self):
        self.assertEqual(self.data['sources'], study.sources())
        self.assertEqual((self.data['kg'], self.data['shape']), (60, 'short'))
        for key in ('pricedDrive', 'physicalFit', 'installedMass', 'rangeValidated'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([(r['case'], r['dt']) for r in self.rows],
                              product(('control', 'revised'), (.00025, .0005)))

    def test_summary_with_incomplete_return(self):
        pitch = dict(load=None, stage='reading', stop='No unique position',
                     stats=dict(maxRiseMm=510.))
        fields = study.fields(pitch, dict(stats=dict(maxRiseMm=505.)))
        self.assertEqual(fields, dict(stage='reading', stop=pitch['stop'], riseMm=505.,
                                      freeMs=None, finalPercent=None))

    def test_completed_summary(self):
        # The earlier tall control had both early and late interruptions.
        prior, = [r for r in cases.b.read('project/nine-expand.json')['rows']
                  if (r['kg'], r['shape'], r['dt']) == (60, 'tall', .00025)]
        p = prior['pitch']
        fields = study.fields(p, dict(stats=dict(maxRiseMm=507.)))
        self.assertAlmostEqual(fields['finalPercent'], 100*p['last']['loadN']/p['load']['initialN'])
        self.assertEqual(fields['freeMs'], 40.)
        self.assertEqual(p['load']['gap']['lateMs'], 36.25)
        self.assertIsNone(fields['stop'])

    def test_geometry_and_model(self):
        for case, source, pair, gear, length, inertia in (
                ('control', 'nine-load', 7., 30., 3.2017172283, 2.8351962759),
                ('revised', 'nine-pack', 8.56, 30.511495584, 3.2018215857, 2.8526007059)):
            # Static boxes predate this replay. The length and pitch inertia
            # are from separate geometry preparation before the time integration.
            prior, = [x for x in cases.b.read('project/' + source + '.json')['rows']
                      if (x['kg'], x['shape'], x['pairKg']) == (60, 'short', pair)]
            for r in self.rows:
                if r['case'] != case:
                    continue
                body = r['body']
                self.assertAlmostEqual(r['gearKg'], gear, places=10)
                self.assertAlmostEqual(r['matchM'], length, places=9)
                self.assertAlmostEqual(body['movingKg'], 60 + gear)
                self.assertAlmostEqual(body['totalKg'], 60 + gear)
                for key in ('upperKg', 'lowerKg'):
                    self.assertAlmostEqual(body[key], prior[key])
                self.assertEqual(body['upperCentre'], [0., *prior['upper']])
                self.assertAlmostEqual(body['upperInertia'][0], inertia, places=9)
                self.assertEqual((body['ratio'], body['capacityAh']), (16, 9))
        for key in ('lowerCentre', 'lowerInertia'):
            self.assertEqual(len({tuple(r['body'][key]) for r in self.rows}), 1)

    def test_failed_readings(self):
        stopped = {(r['case'], r['dt']) for r in self.rows if r['stop']}
        self.assertTrue({('control', .0005), ('revised', .0005)} <= stopped)
        for r in self.rows:
            if not r['stop']:
                continue
            self.assertEqual((r['stage'], r['stop']), ('reading', 'No stationary contact'))
            self.assertIsNone(r['finalPercent'])
            self.assertIsNone(r['freeMs'])
            self.assertGreater(r['riseMm'], 500.)
            for motion in (r['pitch'], r['exact']):
                self.assertEqual((motion['stage'], motion['stop']), (r['stage'], r['stop']))
                self.assertEqual(motion['endS'], 22)
                self.assertIsNone(motion['load'])
                obs = motion['observation']
                self.assertEqual(obs['mode'], 'slide')
                self.assertGreater(obs['loadN'], 0.)
                self.assertNotIn('estimateMm', obs)
            self.assertEqual(r['pitch']['observation'], r['exact']['observation'])
            if r['dt'] == .0005:
                rise, load = {'control': (506.584727, .154623),
                              'revised': (506.481559, .196451)}[r['case']]
                self.assertAlmostEqual(r['riseMm'], rise, places=5)
                self.assertAlmostEqual(r['pitch']['observation']['loadN'], load, places=5)

    def test_completed_motion_and_contact(self):
        for row in self.rows:
            if row['stop']:
                continue
            dt = row['dt']
            initial, = [r for r in self.initial if abs(r['gearKg']-row['gearKg']) < 1e-9]
            self.assertEqual(initial['entry'], 'flat')
            pitch, exact = row['pitch'], row['exact']
            for key in ('stage', 'stop'):
                self.assertEqual(row[key], pitch[key])
            self.assertEqual(pitch['prefixHash'], exact['prefixHash'])
            self.assertEqual(exact['positionErrorMm'], 0.)
            for motion in (pitch, exact):
                self.assertIsNone(motion['stop'])
                self.assertEqual(motion['endS'], 24)
                load, landing = motion['load'], motion['landing']
                self.assertAlmostEqual(load['initialN'], initial['groundN'], places=6)
                self.assertEqual(load['pause']['count'], 1 + round(1 / dt))
                self.assertAlmostEqual(load['endFraction'], motion['last']['loadN']/load['initialN'])
                self.assertEqual(landing['windowS'], .05)
                # Count ticks from saved intervals rather than the downsampled plot.
                first = landing['first']['tick']
                end_window = first + round(.05/dt)
                ticks = late = 0
                previous = first
                for a, z in load['gap']['intervals']:
                    self.assertTrue(previous < a < z <= round(24/dt))
                    ticks += z-a
                    late += max(0, z-max(a, end_window))
                    previous = z
                self.assertAlmostEqual(load['gap']['totalMs'], ticks*dt*1000)
                self.assertAlmostEqual(landing['freeAfterWindowS'], late*dt)
            self.assertAlmostEqual(row['freeMs'], pitch['load']['gap']['totalMs'])
            self.assertLessEqual(row['riseMm'], pitch['stats']['maxRiseMm'])
            self.assertAlmostEqual(row['finalPercent'], 100*pitch['last']['loadN']/initial['groundN'])
            self.assertGreater(row['riseMm'], 500.)
