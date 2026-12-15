"""Offline matched-pair, clock and force checks for the contact response."""
from itertools import product
from math import fsum
import unittest

from scripts import nine_contact as study, nine_contact_cases as cases


class Schedule(unittest.TestCase):
    def test_transient_and_rate(self):
        first = 21.3875
        # The time transform must catch up before the reading. Its reported
        # derivative must actually differentiate the transformed time.
        for t in (first-.01, first, first+.30, 22.):
            tau, rate = cases.phase(t, first)
            self.assertAlmostEqual(tau, t, places=10)
            self.assertAlmostEqual(rate, 1., places=10)
        self.assertAlmostEqual(cases.phase(first+.025, first)[1], .5)
        self.assertAlmostEqual(cases.phase(first+.05, first)[0], first+.05-.0125)
        self.assertAlmostEqual(cases.phase(first+.175, first)[1], 1.1)
        h = 1e-6
        for i in range(301):
            t = first+.001*i
            self.assertEqual(cases.phase(t, None), (t,1.))
            tau, rate = cases.phase(t, first)
            self.assertTrue(first-1e-12 <= tau <= t+1e-12)
            self.assertGreaterEqual(rate, 0.)
            difference = cases.phase(t+h, first)[0] - cases.phase(t-h, first)[0]
            self.assertAlmostEqual(rate, difference/(2*h), places=7)


class ContactComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.rows = cls.report['rows']
        cls.controls = {(kg, r['dt']): r for kg, path in (
            (60, 'project/nine-row-motion.json'), (120, 'project/nine-row-heavy-motion.json'))
            for r in study.read(path)['rows'] if r['case']=='revised'}

    def test_grid_and_matched_controls(self):
        self.assertEqual(self.report['sources'], study.sources())
        self.assertEqual(self.report['shape'], 'short')
        for key in ('pricedDrive','physicalFit','rangeValidated'):
            self.assertIsNone(self.report[key])
        self.assertCountEqual([(r['kg'], r['dt'], r['policy']) for r in self.rows],
                              product((60,120), (.00025,.0005), ('matched','slower')))
        for r in self.rows:
            base = self.controls[r['kg'], r['dt']]
            self.assertEqual(r['pairedRawHash'], base['rawHash'])
            self.assertRegex(r['rawHash'], r'^[0-9a-f]{64}$')
            for key in ('body','order','stepMm','planeMm','gearKg','matchM',
                        'referenceM','target','ascentHash'):
                self.assertEqual(r[key], base[key], key)
            self.assertAlmostEqual(r['body']['movingKg'], r['kg']+r['gearKg'])
            if r['policy']=='matched':
                for key in ('reading','events','summary','stats','packJ','traceHash','rawHash'):
                    self.assertEqual(r[key], base[key], key)

    def test_clearance_scope(self):
        for kg, path in ((60,'project/nine-row-gap.json'), (120,'project/nine-row-heavy-gap.json')):
            gaps = study.read(path)
            old = {r['dt']:r for r in gaps['rows'] if r['case']=='revised'}
            for r in self.rows:
                if r['kg']!=kg:
                    continue
                ref = old[r['dt']]
                self.assertEqual(ref['rawHash'], r['pairedRawHash'])
                lo, hi = r['rangeRad']
                self.assertLess(lo, hi)
                if r['policy']=='matched':
                    self.assertEqual(r['rangeRad'], ref['rangeRad'])
                if ref['rangeRad'][0]<=lo and hi<=ref['rangeRad'][1]:
                    self.assertAlmostEqual(r['frameSpaceMm'], ref['lowerMm']-gaps['radiusMm'])
                else:
                    self.assertIsNone(r['frameSpaceMm'])

    def test_first_command(self):
        paired = {(r['kg'],r['dt']): r for r in self.rows if r['policy']=='matched'}
        for r in self.rows:
            dt, trigger = r['dt'], r['trigger']
            base = paired[r['kg'],dt]
            touch = next(e for e in r['events'] if e['s']>=12 and e['mode']!='free')
            self.assertEqual(trigger['contactS'], touch['s'])
            self.assertEqual(trigger['loadN'], touch['loadN'])
            self.assertGreater(trigger['loadN'], 0)
            if r['policy']=='matched':
                self.assertIsNone(trigger['actionS'])
                self.assertIsNone(trigger['commandS'])
                continue
            first = round(touch['s']/dt)
            period = round(.005/dt)
            command = (first//period + 1)*period
            self.assertAlmostEqual(trigger['actionS'], (first+1)*dt, places=10)
            self.assertAlmostEqual(trigger['commandS'], command*dt, places=10)
            # The floor solve precedes the motor request on a given tick.
            n = command-first+1
            self.assertEqual(r['landingLoadsN'][:n], base['landingLoadsN'][:n])
            self.assertNotEqual(r['landingLoadsN'][n:], base['landingLoadsN'][n:])
            def prefix(row):
                return [e for e in row['events'] if round(e['s']/dt)<=command]
            self.assertEqual(prefix(r), prefix(base))

    def test_contact_intervals_and_impulse(self):
        for r in self.rows:
            dt, events, s = r['dt'], r['events'], r['summary']
            times = [round(e['s']/dt) for e in events]
            self.assertEqual(times, sorted(set(times)))
            self.assertEqual(times[0], 0)
            end = round(s['endS']/dt)
            self.assertLessEqual(times[-1], end)
            first = next(i for i,e in enumerate(events) if e['s']>=12 and e['mode']!='free')
            self.assertEqual(events[first]['s'], s['firstS'])
            loads = r['landingLoadsN']
            self.assertEqual(len(loads), round(.05/dt))
            self.assertGreaterEqual(min(loads), 0)
            gaps = []
            for i, event in enumerate(events):
                a = times[i]
                z = times[i+1] if i+1<len(times) else end
                self.assertAlmostEqual(event['s'], a*dt, places=10)
                if i<first:
                    continue
                offset = a-times[first]
                if offset<len(loads):
                    self.assertEqual(loads[offset], event['loadN'])
                if event['mode']=='free' and a<z:
                    gaps.append([a,z])
                    self.assertFalse(any(loads[offset:z-times[first]]))
            self.assertEqual(s['gaps'], gaps)
            self.assertAlmostEqual(s['freeMs'], sum(z-a for a,z in gaps)*dt*1000)
            impulse = fsum(loads)*dt
            self.assertAlmostEqual(r['impulse50Ns'], impulse, places=10)
            self.assertGreaterEqual(r['impulse250Ns']+1e-10, impulse)
            landing = s['landing']
            if landing:
                self.assertEqual(landing['first']['tick'], times[first])
                self.assertEqual(landing['windowS'], .05)
                self.assertAlmostEqual(landing['impulseNs'], impulse, places=10)
                self.assertEqual(landing['peakN'], max(loads))
                after = sum(max(0,z-max(a,times[first]+len(loads))) for a,z in gaps)
                self.assertAlmostEqual(landing['freeAfterWindowS'], after*dt)

    def test_stop_and_hold(self):
        for r in self.rows:
            s, obs = r['summary'], r['reading']
            if obs:
                mode = next(e['mode'] for e in reversed(r['events']) if e['s']<=22)
                self.assertEqual(mode, s['mode'])
                self.assertEqual(obs['loadN'], s['footN'])
            if s['stop']:
                self.assertNotEqual(s['stage'], 'complete')
                for key in ('lowPercent','highPercent','finalPercent'):
                    self.assertIsNone(s[key])
                if s['stage']=='reading':
                    self.assertEqual(s['endS'], 22.)
                    self.assertNotIn('estimateMm', obs)
                    for key in ('stats','packJ','traceHash'):
                        self.assertIsNone(r[key])
                continue
            self.assertEqual((s['stage'],s['endS'],s['mode']), ('complete',24.,'stick'))
            self.assertIsNotNone(s['landing'])
            initial = r['events'][0]['loadN']
            self.assertAlmostEqual(s['lowPercent'], 100*r['stats']['minHoldLoadN']/initial)
            self.assertAlmostEqual(s['highPercent'], 100*r['stats']['maxHoldLoadN']/initial)
            self.assertTrue(s['lowPercent']<=s['finalPercent']<=s['highPercent'])

    def test_first_quarter_second(self):
        for r in self.rows:
            dt = r['dt']
            first = round(r['trigger']['contactS']/dt)
            width = round(.05/dt)
            bins = r['impulseBinsNs']
            self.assertEqual(len(bins), 5)
            self.assertEqual(r['binCounts'], [width]*5)
            self.assertAlmostEqual(bins[0], fsum(r['landingLoadsN'])*dt, places=10)
            self.assertAlmostEqual(fsum(bins), r['impulse250Ns'], places=10)
            # Event loads are known samples. Excluding all free ticks puts
            # an independent upper bound on each bin when a peak was saved.
            events = [(round(e['s']/dt),e['loadN']) for e in r['events']]
            for i, impulse in enumerate(bins):
                start = first+i*width
                end = start+width
                known = fsum(load for tick,load in events if start<=tick<end)
                self.assertGreaterEqual(impulse+1e-10, known*dt)
                if r['stats']:
                    free = sum(max(0,min(end,b)-max(start,a)) for a,b in r['summary']['gaps'])
                    bound = (width-free)*dt*r['stats']['peakReturnLoadN']
                    self.assertLessEqual(impulse, bound+1e-10)

    def test_recorded_tradeoff(self):
        expected_ms = {(60,.00025):2.25, (60,.0005):1., (120,.00025):38.25, (120,.0005):38.}
        changed = [r for r in self.rows if r['policy']=='slower']
        for row in changed:
            key = row['kg'],row['dt']
            old, = [r for r in self.rows if (r['kg'],r['dt'])==key and r['policy']=='matched']
            s = row['summary']
            self.assertEqual(s['stage'], 'complete')
            self.assertEqual(s['freeMs'], expected_ms[key])
            self.assertEqual(len(s['gaps']), 1 if row['kg']==60 else 2)
            self.assertLess(s['freeMs'], old['summary']['freeMs'])
            for impulse in ('impulse50Ns','impulse250Ns'):
                self.assertLess(row[impulse], old[impulse])
            self.assertEqual(s['lowPercent']<old['summary']['lowPercent'], row['kg']==60)


if __name__ == '__main__':
    unittest.main()
