"""Offline checks for a single standing adjustment across both equipment masses."""
from dataclasses import replace
from hashlib import sha256
import unittest

from scripts import nine_depth_stance as stance, nine_donning as study


GROUPS = ('original', 'next')
MODES = ('fixed10', 'fixed20', 'standing', 'reserve')
PACKS = ('nominal', 'allowance')
MASSES = range(60, 121, 5)


class Boundary(unittest.TestCase):
    # Representative frame, independent of the survey and generator inputs.
    frame = stance.Frame(angle=.06804823456030012, leg=-.01826078738080139,
                         frame_moment=.10637694565282885, carried_above=20.014678812221263,
                         box_mass=19.811495584, y=4.2763619203328, z=-.62450718296704,
                         gravity=9.80665, spring=300., limit=.3490658503988659,
                         gear=30.511495584, fraction=.55)

    def test_every_tenth(self):
        # Search backwards from 120 instead of assuming heel margin rises.
        for height, plane in [(1818, 135), (1555, 170), (1650, 195), (1400, 170), (1420, 170)]:
            with self.subTest(height=height, plane=plane):
                margins = [self.frame.margin(i/10, height, plane) for i in range(600, 1201)]
                last_failure = max((i for i, v in enumerate(margins, 600) if v <= 1e-8), default=599)
                expected = None if last_failure == 1200 else (last_failure+1)/10
                self.assertEqual(study.bounds(self.frame, height, plane), expected)
                if height == 1420:
                    # A brief positive interval does not include the upper endpoint.
                    self.assertLess(margins[-1], 0)
                    self.assertGreater(max(margins), 0)

    def test_exact_contact_is_a_failure(self):
        height = 1600 - self.frame.margin(70, 1600, 170)*640/25
        self.assertAlmostEqual(self.frame.margin(70, height, 170), 0, places=10)
        self.assertGreater(self.frame.margin(70.1, height, 170), 1e-8)
        self.assertEqual(study.bounds(self.frame, height, 170), 70.1)

    def test_edge_direction(self):
        # In the heel equation the sole scales as 25/640 of stature.
        # The front edge never binds for this synthetic frame.
        for shift in (-2.34375, 2.34375):
            direct = study.bounds(self.frame, 1555, 170, shift)
            equivalent = study.bounds(self.frame, 1555 - shift*640/25, 170)
            self.assertEqual(direct, equivalent)

    def test_unguarded_pitch_fails_closed(self):
        with self.assertRaises(ValueError):
            study.bounds(replace(self.frame, spring=1.), 1555, 170)


class Masks(unittest.TestCase):
    def setUp(self):
        self.gear = {s:set() for s in (10, 20, 25)}
        self.limits = {pack:{s:[60.]*64 for s in (10, 20)} for pack in PACKS}

    def test_intersect_by_drawing_before_counting(self):
        for s in (10, 20):
            self.limits['nominal'][s][0] = 65.1
            self.limits['allowance'][s][1] = 65.
        result = study.evaluate(self.gear, set(), self.limits)['standing']['cases']
        self.assertEqual([result[p]['allClear'] for p in PACKS], [63, 63])
        both = result['both']
        self.assertEqual((both['allClear'], both['lostAt60'], both['minimumKg']), (62, 2, 65.1))
        self.assertEqual([both['passAtKg'][str(m)] for m in (60, 65, 70)], [62, 63, 64])

    def test_same_count_different_survivors(self):
        self.gear[10].add((0, 26))
        self.gear[20].add((1, 26))
        self.gear[25].add((1, 0))
        result = study.evaluate(self.gear, {(2, 0), (2, 26)}, self.limits)
        self.assertEqual(result['standing']['chosen20'], 64)
        self.assertEqual(result['reserve']['chosen20'], 63)
        self.assertEqual(result['reserve']['geometryClear'], 63)
        case = result['standing']['cases']['both']
        self.assertEqual(case['allClear'], result['fixed10']['cases']['both']['allClear'])
        self.assertEqual((case['allClear'], case['gainedVsFixed10'], case['lostVsFixed10']), (62, 1, 1))
        self.assertEqual(case['oracleClear'], 63)

    def test_oracle_must_not_switch_settings_between_packs(self):
        self.limits['nominal'][10][0] = 70.
        self.limits['allowance'][20][0] = 70.
        for row in study.evaluate(self.gear, set(), self.limits).values():
            cases = row['cases']
            self.assertEqual([cases[p]['oracleClear'] for p in PACKS], [64, 64])
            self.assertEqual(cases['both']['oracleClear'], 63)

    def test_missing_boundary_and_fallback(self):
        self.gear[20].add((0, 0))
        self.limits['allowance'][10][0] = None
        result = study.evaluate(self.gear, set(), self.limits)['standing']
        self.assertEqual(result['chosen20'], 63)
        self.assertEqual(result['geometryClear'], 64)
        self.assertIsNone(result['cases']['both']['minimumKg'])
        self.assertEqual(result['cases']['both']['passAtKg']['120'], 63)
        self.assertEqual(result['cases']['nominal']['allClear'], 64)

    def test_empty_and_incomplete_are_distinct(self):
        blocked = {(i, 0) for i in range(64)}
        cases = study.evaluate(self.gear, blocked, self.limits)['standing']['cases']
        self.assertEqual(cases['both']['allClear'], 0)
        self.assertIsNone(cases['both']['minimumKg'])
        self.limits['nominal'][10].pop()
        with self.assertRaises(ValueError):
            study.evaluate(self.gear, blocked, self.limits)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.previous = study.read('project/nine-row-choice.json')

    def test_inputs_and_scope(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        key = 'project/nine-row-choice.json'
        self.assertEqual(d['sources'][key], sha256((stance.b.ROOT/key).read_bytes()).hexdigest())
        self.assertEqual((d['drawingsPerGroup'], d['posesPerDrawing']), (64, 27))
        self.assertEqual((d['wearerKg'], d['thresholdStepKg'], d['framesPerPack']), ([60, 120], .1, 9))
        self.assertEqual((d['edgeShiftMm'], d['marginEpsilonMm']), (2.34375, 1e-8))
        for k in ('loadedMotion', 'physicalFit', 'frameClearance', 'addedMass'):
            self.assertIsNone(d[k])
        self.assertAlmostEqual(d['gearKg']['nominal'], 30.511495584)
        self.assertAlmostEqual(d['gearKg']['allowance'], 31.56)

    def test_membership_and_archived_endpoints(self):
        for group in GROUPS:
            self.assertCountEqual(self.data[group], MODES)
            for mode in MODES:
                row = self.data[group][mode]
                prior = self.previous[group]['combined'][mode]
                for field in ('chosen20', 'gear', 'harness', 'geometryClear'):
                    self.assertEqual(row[field], prior[field])
                n = row['geometryClear']
                for pack in PACKS:
                    for kg in ('60', '120'):
                        self.assertEqual(row['cases'][pack]['passAtKg'][kg],
                                         prior['cases'][pack][kg]['allClear'])
                for mass in MASSES:
                    a, b, both = [row['cases'][p]['passAtKg'][str(mass)] for p in (*PACKS, 'both')]
                    self.assertTrue(a+b-n <= both <= min(a, b))
                for pack in (*PACKS, 'both'):
                    result = row['cases'][pack]
                    counts = [result['passAtKg'][str(m)] for m in MASSES]
                    self.assertEqual(counts, sorted(counts))
                    self.assertEqual(counts[0], result['allClear'])
                    ten = self.data[group]['fixed10']['cases'][pack]
                    twenty = self.data[group]['fixed20']['cases'][pack]
                    self.assertEqual(result['oracleClear'], ten['allClear'] + twenty['gainedVsFixed10'])
                    self.assertTrue(counts[0] <= result['oracleClear'] <= 64-row['harness'])
                    self.assertEqual(result['lostAt60'], n - counts[0])
                    self.assertEqual(counts[-1], n)
                    threshold = result['minimumKg']
                    self.assertTrue(60 <= threshold <= 120)
                    self.assertTrue(result['forward']['allClear'] <= counts[0] <= result['rearward']['allClear'])
                    self.assertLessEqual(result['rearward']['minimumKg'], threshold)
                    if result['forward']['minimumKg'] is not None:
                        self.assertGreaterEqual(result['forward']['minimumKg'], threshold)
                    self.assertAlmostEqual(10*threshold, round(10*threshold))
                    for mass, count in zip(MASSES, counts, strict=True):
                        self.assertEqual(count == n, mass >= threshold)
                    for base, suffix in [('fixed10', 'Fixed10'), ('standing', 'Standing')]:
                        ref = self.data[group][base]['cases'][pack]['allClear']
                        gained, lost = result['gainedVs'+suffix], result['lostVs'+suffix]
                        self.assertEqual(ref+gained-lost, result['allClear'])
                        self.assertTrue(0 <= lost <= ref and 0 <= gained <= 64-ref)
                        if mode == base:
                            self.assertEqual((gained, lost), (0, 0))

    def test_standing_intersection(self):
        # Every geometry survivor clears nominal at both endpoints and
        # allowance at 120. The remaining failures are the 60 kg allowance set.
        for group, clear, both in [('original', 55, 51), ('next', 57, 54)]:
            row = self.data[group]['standing']
            self.assertEqual(row['geometryClear'], clear)
            self.assertEqual(row['cases']['nominal']['allClear'], clear)
            self.assertEqual(row['cases']['both']['allClear'], both)


if __name__ == '__main__':
    unittest.main()
