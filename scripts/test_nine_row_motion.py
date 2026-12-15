"""Offline regression for the two row layouts. No new integrations or survey access."""
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from scripts import nine_near_summary as metrics
from scripts import nine_row_motion as study


STEPS = (.00025, .0005)
LAYOUTS = (('LDB', 0), ('LBD', 10))


def digest(trace):
    return sha256(json.dumps(trace, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def relocated(body):
    """Calculate the change at the segment centre, independently of the solver."""
    # Old LDB drawing at a 155 mm plane. L stays fixed. D moves up by the
    # height of B plus the gap. B moves down by the height of D plus the gap.
    masses = [3.2*.45359237, 1.42, 1.42, 4.28, 4.28]
    old = [(0, 199.2, -190.56), (-101.1, 183, -183), (101.1, 183, -183),
           (-76.5, 353.4, -182.45), (76.5, 353.4, -182.45)]
    new = [(x, y+(153 if i < 3 else -155.4), z+10) for i, (x, y, z) in enumerate(old)]
    mass = body['upperKg']
    initial = body['upperCentre']
    centre = [v+sum(w*(b[i]-a[i]) for w, a, b in zip(masses, old, new))/(1000*mass)
              for i, v in enumerate(initial)]
    # Translate the complete old segment to the new centre. Remove the old
    # five box contributions there, then add the corresponding new ones.
    def moment(v, axis):
        return sum((v[i]-centre[i])**2 for i in range(3) if i != axis)

    def part(v, axis):
        return moment([x/1000 for x in v], axis)

    inertia = [v + mass*moment(initial, i) +
               sum(w*(part(b, i)-part(a, i)) for w, a, b in zip(masses, old, new))
               for i, v in enumerate(body['upperInertia'])]
    return centre, inertia


class RowMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.records = cls.data['rows']
        cls.weights = {r['dt']: r for r in study.read('project/nine-weighted.json')['rows']
                       if r['case'] == 'revised'}
        cls.prior = {r['dt']: r for r in study.read('project/nine-reverse.json')['rows']
                     if r['case'] == 'revised' and r['method'] == 'pitch'}
        cls.static = {(r['order'], r['stepMm']): r for r in
                      study.read('project/nine-row-frame.json')['rows'] if r['planeMm'] == 155}

    def test_paired_runs(self):
        self.assertEqual(self.data['sources'], study.sources())
        self.assertEqual((self.data['kg'], self.data['shape']), (60, 'short'))
        for k in ('pricedDrive', 'physicalFit', 'rangeValidated'):
            self.assertIsNone(self.data[k])
        self.assertCountEqual([(r['order'], r['stepMm'], r['dt']) for r in self.records],
                              [(o, s, dt) for o, s in LAYOUTS for dt in STEPS])
        self.assertEqual(len({r['rawHash'] for r in self.records}), 4)
        targets = {}
        for r in self.records:
            self.assertRegex(r['rawHash'], r'^[0-9a-f]{64}$')
            self.assertRegex(r['ascentHash'], r'^[0-9a-f]{64}$')
            self.assertEqual(r['planeMm'], 155)
            self.assertEqual((r['target']['k'], r['target']['lineShare']), (2, .995))
            self.assertAlmostEqual(r['target']['groundN'], (60+r['gearKg'])*9.80665*.005)
            pair = (r['matchM'], r['referenceM'])
            self.assertEqual(pair, (r['target']['matchM'], r['target']['referenceM']))
            self.assertEqual(pair, targets.setdefault(r['order'], pair))
            self.assertGreater(pair[1], pair[0])
        for a, b in zip(targets['LDB'], targets['LBD']):
            self.assertNotAlmostEqual(a, b, places=7)

    def test_signed_inertia_and_centres(self):
        for row in self.records:
            b, old = row['body'], self.weights[row['dt']]['body']
            self.assertAlmostEqual(row['gearKg'], 30.511495584)
            self.assertAlmostEqual(b['totalKg'], 60+row['gearKg'])
            self.assertAlmostEqual(b['movingKg'], b['totalKg'])
            self.assertAlmostEqual(b['lowerKg']+b['upperKg'], b['totalKg'])
            ref = self.static[row['order'], row['stepMm']]
            self.assertEqual(ref['entry'], 'flat')
            for value, expected in zip(b['upperCentre'], [0, *ref['upper']], strict=True):
                self.assertAlmostEqual(value, expected, places=11)
            self.assertAlmostEqual(row['events'][0]['loadN'], ref['groundN'], places=5)
            self.assertEqual((b['capacityAh'], b['ratio']), (9, 16))
            if row['order'] == 'LDB':
                self.assertEqual(b, old)
                continue
            centre, inertia = relocated(old)
            for key, values in [('upperCentre', centre), ('upperInertia', inertia)]:
                for value, expected in zip(b[key], values, strict=True):
                    self.assertAlmostEqual(value, expected, places=11)
            for k in set(old)-{'upperCentre', 'upperInertia'}:
                self.assertEqual(b[k], old[k])

    def test_revised_ledger_is_the_control(self):
        for r in self.records:
            prior = self.prior[r['dt']]
            if r['order'] == 'LDB':
                for k in ('matchM', 'referenceM', 'events', 'gearKg', 'ascentHash'):
                    self.assertEqual(r[k], prior[k])
                self.assertEqual(r['traceHash'], digest(prior['trip']['trace']))
                self.assertEqual(r['reading'], prior['observed'])
                self.assertEqual(r['summary'], metrics.summarize(prior))
                for k in ('stats', 'packJ'):
                    self.assertEqual(r[k], prior['trip'][k])
                self.assertEqual(len(r['summary']['gaps']), 2)
                self.assertAlmostEqual(r['summary']['freeMs'], 33 if r['dt'] == .00025 else 32.5)
            else:
                self.assertNotEqual(r['events'], prior['events'])
                self.assertNotEqual(r['ascentHash'], prior['ascentHash'])
                if r['traceHash'] is not None:
                    self.assertNotEqual(r['traceHash'], digest(prior['trip']['trace']))

    def test_paired_tradeoffs(self):
        # Grid refinement reverses the ordering of the peak return force.
        for dt in STEPS:
            group = {v['order']: v for v in self.records if v['dt'] == dt}
            original, changed = group['LDB'], group['LBD']
            for run in group.values():
                self.assertIsNone(run['summary']['stop'])
                self.assertEqual(len(run['summary']['gaps']), 2)
            self.assertEqual(changed['summary']['freeMs'], 34 if dt == .00025 else 33)
            self.assertLess(original['summary']['lowPercent'], 89)
            self.assertTrue(97 < changed['summary']['lowPercent'] < 98)
            self.assertLess(changed['stats']['minWeakShareFree'], original['stats']['minWeakShareFree'])
            self.assertEqual(changed['stats']['peakReturnLoadN'] > original['stats']['peakReturnLoadN'],
                             dt == .00025)

    def test_contact_intervals(self):
        for row in self.records:
            dt, events, s = row['dt'], row['events'], row['summary']
            ticks = [round(v['s']/dt) for v in events]
            last = round(s['endS']/dt)
            self.assertEqual(ticks[0], 0)
            self.assertEqual(ticks, sorted(set(ticks)))
            self.assertLessEqual(ticks[-1], last)
            # Integrate each interval independently, excluding the main ascent.
            first = None
            gaps = []
            for e, a, b in zip(events, ticks, ticks[1:]+[last], strict=True):
                self.assertAlmostEqual(e['s'], dt*a, places=9)
                if e['mode'] == 'free':
                    if first is not None and b > a:
                        gaps.append([a, b])
                elif first is None and e['s'] >= 12:
                    first = e['s']
            self.assertEqual(s['firstS'], first)
            if first is None:
                self.assertIsNone(s['freeMs'])
            else:
                self.assertEqual(s['gaps'], gaps)
                self.assertAlmostEqual(s['freeMs'], dt*1000*sum(b-a for a, b in gaps))
            if s['stop']:
                self.assertNotEqual(s['stage'], 'complete')
                for k in ('lowPercent', 'highPercent', 'finalPercent'):
                    self.assertIsNone(s[k])
            else:
                self.assertEqual((s['stage'], s['endS'], s['mode']), ('complete', 24., 'stick'))
                self.assertRegex(row['traceHash'], r'^[0-9a-f]{64}$')
                self.assertGreater(row['packJ'], 0)
                self.assertAlmostEqual(s['paidErrorMm'], row['reading']['paidMm']-1000*row['referenceM'])
                stats = row['stats']
                self.assertLess(stats['maxAccelError'], 1e-6)
                self.assertEqual(stats['maxRiseMm'], s['riseMm'])
                for key, field in [('minHoldLoadN', 'lowPercent'), ('maxHoldLoadN', 'highPercent')]:
                    self.assertAlmostEqual(s[field], 100*stats[key]/events[0]['loadN'])
                self.assertTrue(s['lowPercent'] <= s['finalPercent'] <= s['highPercent'])


class FailedReturn(unittest.TestCase):
    def test_rejected_reading_and_early_floor_stop(self):
        # Minimal in-memory inputs for the aggregate path. A failed floor solve
        # returns a partial trace with no pack-energy key.
        dt = .0005
        gear = study.read('project/nine-row-frame.json')['gearKg']
        body = dict(totalKg=60+gear, movingKg=60+gear, capacityAh=9, ratio=16)
        target = dict(matchM=3.20, referenceM=3.20003)
        events = [dict(s=t, mode=m) for t, m in [(0, 'stick'), (1, 'free'),
                                                (21, 'slide'), (21.995, 'free')]]
        base = dict(case='revised', dt=dt, order='LBD', stepMm=10, planeMm=155, body=body,
                    target=target, ascent=dict(stop=None, end=12, trace=[dict(s=12)]))
        result = dict(case='revised', dt=dt, job=[60, 'short', dt, 1.9], method='pitch',
                      gearKg=gear, events=events, ascentHash=digest(base['ascent']['trace']), **target)
        partial = dict(stop='Floor solve returned 2 modes', end=21.998, prefixChecked=481,
                       stats=dict(maxRiseMm=506., maxAccelError=0), trace=[dict(s=0)])
        rejected = dict(result, observed=dict(mode='free', loadN=0, paidMm=3200),
                        trip=None, noEstimate='No stationary contact')
        stopped = dict(result, observed={}, trip=partial)
        for record, stage, gap in [(stopped, 'before reading', 3.), (rejected, 'reading', 5.)]:
            with patch.object(study.cases, 'filename') as path:
                path.return_value.read_bytes.return_value = json.dumps(dict(base, result=record)).encode()
                row = study.row(None, 'revised', dt, target)
            self.assertIsNone(row['packJ'])
            self.assertEqual(row['summary']['stage'], stage)
            self.assertTrue(row['summary']['stop'])
            self.assertEqual(row['summary']['freeMs'], gap)
            for k in ('lowPercent', 'finalPercent', 'highPercent'):
                self.assertIsNone(row['summary'][k])
            if record['trip']:
                self.assertEqual(row['traceHash'], digest(partial['trace']))
            else:
                self.assertIsNone(row['traceHash'])


if __name__ == '__main__':
    unittest.main()
