"""Check a common tensioned start and contact changes on each simulator grid."""
from itertools import product
import unittest

from scripts import nine_heel as study


class ContactTiming(unittest.TestCase):
    def test_clip_to_reading(self):
        def event(s, mode):
            load = 0. if mode == 'free' else 12.
            return dict(s=s, mode=mode, loadN=load, frontN=load, rearN=0.)
        events = [event(0., 'stick'), event(1., 'free'), event(21., 'slide'),
                  event(21.25, 'free'), event(21.5, 'stick'), event(21.875, 'free'),
                  event(22.5, 'slide')]
        for dt in (.00025, .0005):
            first, gap = study.contact(events, dt, 24., dict(mode='free'))
            self.assertEqual(first, dict(events[2], edge='front'))
            self.assertEqual(gap['untilS'], 22.)
            self.assertEqual(gap['totalMs'], 375.)
            self.assertEqual(gap['intervals'][-1][-1], round(22/dt))
            self.assertEqual(study.contact(events[:2], dt, 20., None), (None, None))
            with self.assertRaisesRegex(ValueError, 'Reading disagrees'):
                study.contact(events, dt, 24., dict(mode='stick'))

    def test_separate_stops(self):
        up = dict(stop=None, end=12, trace=[None]*481)
        data = dict(ascent=up, trip=None, observed=dict(mode='slide'), noEstimate='No stationary contact')
        self.assertEqual(study.outcome(data), ('reading', 'No stationary contact', 22.))
        trip = dict(stop='traction or line force', end=21.5, prefixChecked=481)
        self.assertEqual(study.outcome(dict(ascent=up, trip=trip, observed={})),
                         ('before reading', trip['stop'], 21.5))


class HeelReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.b.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        prior = study.b.read(study.previous.OUTPUT)
        cls.controls = {r['dt']: r for r in prior['rows'] if r['case'] == 'revised'}

    def test_archive(self):
        self.assertEqual(self.data['sources'], study.sources())
        self.assertEqual((self.data['kg'],self.data['shape'],self.data['pairKg']), (60,'short',8.56))
        self.assertAlmostEqual(self.data['packKg'], 3.2*.45359237)
        for k in ('transition','pricedDrive','installedMass','physicalFit','rangeValidated'):
            self.assertIsNone(self.data[k])
        self.assertCountEqual([(r['case'], r['dt']) for r in self.rows],
                              product(('rearward','original','forward'), (.0005,.00025)))
        for r in self.rows:
            old = self.controls[r['dt']]
            for k in ('matchM', 'gearKg'):
                self.assertEqual(r[k], old[k])
            if r['case'] == 'original':
                for k in ('ascentHash','riseMm','stage','stop'):
                    self.assertEqual(r[k], old[k])
                self.assertEqual(r['observation'], old['pitch']['observation'])
                self.assertEqual(r['endS'], old['pitch']['endS'])

    def test_only_heel_changed(self):
        before = next(r['initial'] for r in self.rows if r['case'] == 'original')
        prior, = [r for r in study.b.read('project/nine-preload.json')['rows']
                  if r['pairKg'] == 8.56 and r['packKg'] == self.data['packKg']]
        for r in self.rows:
            start = r['initial']
            shift = dict(rearward=-2.34375, original=0., forward=2.34375)[r['case']]
            self.assertEqual(r['shiftMm'], shift)
            self.assertEqual(start['entry'], 'no flat start' if shift > 0 else 'flat')
            for k in ('pose','paidM','pullN','groundN','horizontalN','contactM'):
                self.assertEqual(start[k], before[k])
            for k in ('heelMm','loadedHeelMm'):
                self.assertAlmostEqual(start[k], prior[k]-shift)
            heel, toe = start['soleM']
            self.assertAlmostEqual(1000*(heel-before['soleM'][0]), shift)
            self.assertEqual(toe, before['soleM'][1])
            self.assertGreater(min(start['rearN'], start['frontN']), 0.)
            total = start['rearN'] + start['frontN']
            self.assertAlmostEqual(total, prior['groundN'], places=5)
            self.assertAlmostEqual(1000*(toe-heel)*start['frontN']/total, start['loadedHeelMm'], places=5)
            self.assertLess(start['maxInitialRate'], 1e-8)
            self.assertLess(abs(start['gapM']), 1e-9)

    def test_contact_history(self):
        for r in self.rows:
            dt, events = r['dt'], r['returnEvents']
            self.assertGreater(r['riseMm'], 500.)
            lift = next(e for e in events if e['mode'] == 'free')
            self.assertEqual(lift['s'], r['liftS'])
            touch = next(e for e in events if e['s'] >= 12 and e['loadN'] > 0)
            self.assertEqual(r['firstTouch']['s'], touch['s'])
            self.assertEqual(r['firstTouch']['loadN'], touch['loadN'])
            self.assertTrue(r['liftS'] < 12 <= touch['s'] <= 22)
            self.assertEqual(r['gap']['untilS'], 22.)
            # Count all free ticks after impact independently from the interval list.
            start, stop = round(touch['s']/dt), round(22/dt)
            modes = {round(e['s']/dt): e['mode'] for e in events}
            mode = None
            free = 0
            for tick in range(start, stop):
                mode = modes.get(tick, mode)
                free += mode == 'free'
            self.assertAlmostEqual(free*1000*dt, r['gap']['totalMs'])
            self.assertEqual(modes.get(stop,mode), r['observation']['mode'])
            if r['stage'] == 'reading':
                self.assertEqual(r['endS'], 22.)
                self.assertNotIn('estimateMm', r['observation'])
                if r['stop'] == 'No stationary contact':
                    self.assertTrue(r['observation']['mode'] != 'stick' or r['observation']['loadN'] <= 0)

    def test_coarse_pairing(self):
        # heel location is reported in a coordinate tied to the changed edge.
        # Compare the actual front pivot at the reading instead.
        rows = [r for r in self.rows if r['dt'] == .0005]
        ref, = [r for r in rows if r['case'] == 'original']
        for r in rows:
            self.assertEqual((r['stage'], r['stop']), ('reading', 'No stationary contact'))
            self.assertEqual(r['liftS'], 1.1405)
            self.assertEqual(r['firstTouch']['s'], 21.3945)
            self.assertEqual(r['firstTouch']['edge'], 'front')
            self.assertEqual(len(r['gap']['intervals']), 3)
            self.assertAlmostEqual(r['gap']['totalMs'], 408.)
            obs = r['observation']
            self.assertEqual((obs['mode'], obs['pivot']), ('slide', 'front'))
            for key in ('paidMm', 'pullN', 'loadN'):
                self.assertAlmostEqual(obs[key], ref['observation'][key])
            def front(row):
                heel, toe = row['initial']['soleM']
                return row['observation']['location'] + toe - heel
            self.assertAlmostEqual(front(r), front(ref), places=10)
