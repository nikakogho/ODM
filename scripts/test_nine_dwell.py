"""Check the hold against the interrupted return and the saved contact intervals."""
from itertools import product
import unittest

from scripts import nine_dwell as dwell, nine_weighted as weighted


class Dwell(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = dwell.b.read(dwell.OUTPUT)
        cls.rows = cls.data['rows']
        cls.prior = dwell.b.read(weighted.OUTPUT)

    def test_same_motion_to_reading(self):
        self.assertEqual(self.data['sources'], dwell.sources())
        self.assertEqual(self.prior['sources'], weighted.sources())
        self.assertIsNone(self.data['finalTransfer'])
        self.assertIsNone(self.data['physicalFit'])
        self.assertCountEqual([(r['case'], r['dt']) for r in self.rows],
                              product(('control', 'revised'), (.00025, .0005)))
        for row in self.rows:
            ref, = [r for r in self.prior['rows']
                    if (r['case'], r['dt']) == (row['case'], row['dt'])]
            for key in ('body', 'gearKg', 'matchM', 'ascentHash'):
                self.assertEqual(row[key], ref[key])
            obs = row['reading']
            keys = ('mode', 'loadN', 'pullN', 'paidMm', 'pivot', 'location')
            for method in ('pitch', 'exact'):
                prior = ref[method]['observation']
                self.assertEqual(obs, {key: prior[key] for key in keys})
            self.assertNotIn('estimateMm', obs)
            start = row['samples'][0]
            for key in ('loadN', 'pullN'):
                self.assertEqual(start[key], obs[key])

    def test_contact_ticks(self):
        for row in self.rows:
            dt, landing, gaps = row['dt'], row['landing'], row['gaps']
            end_tick = round(row['endS'] / dt)
            self.assertAlmostEqual(end_tick * dt, row['endS'])
            self.assertTrue(22 <= row['endS'] <= 24)
            first = landing['first']['tick']
            self.assertAlmostEqual(row['firstS'], first * dt)
            self.assertTrue(12 < row['firstS'] <= 22)
            window = first + round(.05 / dt)
            self.assertAlmostEqual(landing['windowS'], (min(window, end_tick) - first)*dt)
            previous = first
            free = set()
            for a, z in gaps['intervals']:
                self.assertTrue(previous < a <= z <= end_tick)
                if a == z:
                    self.assertIsNone(row['stop'])
                    self.assertEqual(a, end_tick)
                free.update(range(a, z))
                previous = z
            late = sum(t >= window for t in free)
            self.assertAlmostEqual(gaps['totalMs'], 1000 * len(free) * dt)
            self.assertAlmostEqual(gaps['lateMs'], 1000 * late * dt)
            # Reconstruct free ticks during the hold from the separate mode log.
            mode = row['reading']['mode']
            start = tick = round(22 / dt)
            observed = set()
            for i, event in enumerate(row['events']):
                end = round(event['s'] / dt)
                self.assertAlmostEqual(end * dt, event['s'])
                self.assertTrue(tick <= end <= end_tick)
                if row['stop']:
                    self.assertLess(end, end_tick)
                if end == start:
                    self.assertEqual(i, 0)
                    self.assertEqual(event['mode'], mode)
                else:
                    self.assertGreater(end, tick)
                    self.assertNotEqual(event['mode'], mode)
                if mode == 'free':
                    observed.update(range(tick, end))
                tick, mode = end, event['mode']
            if mode == 'free':
                observed.update(range(tick, end_tick))
            self.assertEqual(observed, {t for t in free if t >= start})
            # The observer sees the last tick of a successful run, whereas
            # interval durations exclude that endpoint and a failed solve.
            extra = int(not row['stop'] and mode == 'free' and end_tick >= window)
            self.assertAlmostEqual(landing['freeAfterWindowS'], (late + extra) * dt)

    def test_support_during_hold(self):
        stances = dwell.b.read('project/nine-preload.json')['rows']
        for row in self.rows:
            points, pause = row['samples'], row['pause']
            dt = row['dt']
            last = round(row['endS'] / dt)
            if row['stop']:
                self.assertTrue(row['stop'].startswith('Floor solve returned'))
                self.assertIsNone(row['final'])
                last -= 1  # No observation at the first unsolved step.
            else:
                self.assertEqual(row['endS'], 24)
                self.assertEqual(points[-1], row['final'])
            # The return logger saves 25 ms samples. Its observer keeps
            # every fourth sample and the last available one on early exit.
            grid = round(.025 / dt)
            ticks = set(range(round(22 / dt), last+1, 4*grid))
            ticks.add(last // grid * grid)
            self.assertEqual([round(x['s'] / dt) for x in points], sorted(ticks))
            for point, tick in zip(points, sorted(ticks), strict=True):
                self.assertAlmostEqual(point['s'], tick*dt)
            count = max(0, last + 1 - round(23 / dt))
            if not count:
                self.assertIsNone(pause)
                continue
            self.assertEqual(pause['count'], count)
            stance, = [r for r in stances if abs(r['gearKg'] - row['gearKg']) < 1e-9]
            self.assertEqual(stance['entry'], 'flat')
            # Every 100 ms sample must lie inside the all-step last-second bounds.
            for point in points:
                if point['s'] < 23:
                    continue
                self.assertLessEqual(pause['minPullN'], point['pullN'])
                self.assertGreaterEqual(pause['maxPullN'], point['pullN'])
                self.assertLessEqual(pause['minWallN'], point['wallN'])
                error = abs(point['loadN'] - stance['groundN'])
                self.assertLessEqual(error, pause['maxLoadErrorN'] + 1e-6)
