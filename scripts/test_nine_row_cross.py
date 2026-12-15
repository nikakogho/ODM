"""Offline controls for swapping absolute return requests between virtual layouts."""
from itertools import product
import unittest

from scripts import nine_row_cross as study, nine_row_cross_cases as cases


class CrossedTargets(unittest.TestCase):
    def test_absolute_swap(self):
        # The donor's absolute target is shorter than the recipient's full
        # support reference even though it exceeds the donor's own reference.
        donor = dict(referenceM=3.20, matchM=3.19, deltaMm=10.)
        result = cases.target('controlCross', (None, None, None, 3.21), donor)
        self.assertEqual(result['sourceCase'], 'revised')
        self.assertEqual(result['referenceM'], 3.20)
        self.assertEqual(result['matchM'], 3.21)
        self.assertAlmostEqual(result['deltaMm'], -10)
        self.assertAlmostEqual(result['sourceDeltaMm'], 10)


class CrossedMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = cases.b.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        baseline = cases.b.read('project/nine-row-motion.json')['rows']
        cls.original = {(v['order'], v['dt']): v for v in baseline}

    def test_sources_and_cases(self):
        self.assertEqual(self.data['sources'], study.sources())
        self.assertEqual((self.data['kg'], self.data['shape']), (60, 'short'))
        for k in ('pricedDrive', 'physicalFit', 'rangeValidated', 'precisionRequired'):
            self.assertIsNone(self.data[k])
        self.assertCountEqual([(v['order'], v['dt']) for v in self.rows],
                              product(('LDB', 'LBD'), (.00025, .0005)))
        self.assertEqual(len({v['rawHash'] for v in self.rows}), 4)
        for r in self.rows:
            self.assertRegex(r['rawHash'], r'^[0-9a-f]{64}$')
            own = self.original[r['order'], r['dt']]
            self.assertNotEqual(r['rawHash'], own['rawHash'])
            self.assertEqual(r['pairedRawHash'], own['rawHash'])
            for key in ('case', 'gearKg', 'body', 'stepMm', 'planeMm', 'matchM', 'ascentHash'):
                self.assertEqual(r[key], own[key])
            self.assertEqual([v for v in r['events'] if v['s'] <= 20.5],
                             [v for v in own['events'] if v['s'] <= 20.5])
            self.assertNotEqual(r['traceHash'], own['traceHash'])

    def test_reference_mapping_and_sign(self):
        for r in self.rows:
            own = self.original[r['order'], r['dt']]
            other = self.original['LBD' if r['order'] == 'LDB' else 'LDB', r['dt']]
            target = r['target']
            self.assertEqual(r['sourceCase'], other['case'])
            self.assertEqual(target['sourceCase'], other['case'])
            self.assertEqual(target['sourceTarget'], other['target'])
            self.assertEqual(target['sourceMatchM'], other['matchM'])
            self.assertEqual(target['sourceDeltaMm'], other['target']['deltaMm'])
            self.assertEqual(target['referenceM'], r['referenceM'])
            self.assertEqual(r['referenceM'], other['referenceM'])
            self.assertEqual(target['matchM'], own['matchM'])
            shift = 1000*(other['referenceM']-own['referenceM'])
            self.assertAlmostEqual(r['shiftMm'], shift, places=10)
            self.assertAlmostEqual(abs(shift), .2174175136, places=9)
            self.assertAlmostEqual(target['deltaMm'], own['target']['deltaMm']+shift, places=9)
            self.assertEqual(target['deltaMm'] < 0, r['order'] == 'LDB')

    def test_stops_are_not_completions(self):
        for row in self.rows:
            s, reading = row['summary'], row['reading']
            if s['stop'] is None:
                self.assertEqual((s['stage'], s['endS'], s['mode']), ('complete', 24, 'stick'))
                self.assertIn('estimateMm', reading)
                self.assertTrue(s['lowPercent'] <= s['finalPercent'] <= s['highPercent'])
                self.assertIsNotNone(row['stats'])
                self.assertIsNotNone(row['packJ'])
            else:
                self.assertIn(s['stage'], ('before reading', 'reading', 'after reading'))
                self.assertLessEqual(s['endS'], 24)
                for k in ('lowPercent', 'highPercent', 'finalPercent'):
                    self.assertIsNone(s[k])
                if s['stage'] == 'reading':
                    self.assertEqual(s['endS'], 22)
                    self.assertNotIn('estimateMm', reading)
                    for k in ('stats', 'packJ', 'traceHash'):
                        self.assertIsNone(row[k])
            if reading:
                self.assertEqual(s['mode'], reading['mode'])
                self.assertEqual(s['footN'], reading['loadN'])
                self.assertAlmostEqual(s['paidErrorMm'], reading['paidMm']-1000*row['referenceM'])
                self.assertEqual(s['mode'], [e for e in row['events'] if e['s'] <= 22][-1]['mode'])

    def test_partial_contact_history(self):
        for r in self.rows:
            dt, s, events = r['dt'], r['summary'], r['events']
            ticks = [round(e['s']/dt) for e in events]
            end = round(s['endS']/dt)
            self.assertEqual(ticks, sorted(set(ticks)))
            self.assertEqual(ticks[0], 0)
            self.assertLessEqual(ticks[-1], end)
            first = next((i for i, e in enumerate(events) if e['s'] >= 12 and e['mode'] != 'free'), None)
            if first is None:
                for k in ('firstS', 'gaps', 'freeMs'):
                    self.assertIsNone(s[k])
                continue
            self.assertEqual(s['firstS'], events[first]['s'])
            gaps = [[ticks[i], ticks[i+1] if i+1 < len(ticks) else end]
                    for i in range(first+1, len(ticks))
                    if events[i]['mode'] == 'free' and ticks[i] < end]
            self.assertEqual(s['gaps'], gaps)
            self.assertAlmostEqual(s['freeMs'], 1000*dt*sum(b-a for a, b in gaps))

    def test_recorded_asymmetry_and_time_step(self):
        for row in self.rows:
            s = row['summary']
            if row['case'] == 'control':
                self.assertEqual((s['stage'], s['stop']), ('reading', 'No stationary contact'))
                self.assertEqual((s['footN'], s['mode']), (0, 'free'))
                self.assertIsNone(s['firstS'])
                self.assertIsNone(s['freeMs'])
            else:
                self.assertEqual(s['stage'], 'complete')
                self.assertIsNone(s['stop'])
                self.assertTrue(43 < s['footN'] < 44)
                self.assertEqual(s['freeMs'], .5 if row['dt'] == .00025 else 0.)


if __name__ == '__main__':
    unittest.main()
