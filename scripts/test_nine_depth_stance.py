"""Offline controls for the static heel comparison. No survey records are fetched."""
from math import cos, dist, sin
import unittest
from unittest.mock import patch

from scipy.optimize import bisect

from scripts import nine_depth_stance as study


class Moments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = {}
        spans = study.load.study.cases.spans
        geometry = spans.geometry

        def record(case, *args):
            route, info = geometry(case, *args)
            # Use the actual sixteen uncompressed line segments in drawing
            # coordinates. At flat stance their z axis is world forward.
            trial = route['trial']['segments']
            lines = [line for j in range(2) for line in (
                *trial[5*j:5*j+3], *route['low'][3*j:3*j+3], *route['high'][2*j:2*j+2])]
            cls.paths[case[1].kg, case[0]] = lines
            return route, info

        with patch.object(spans, 'geometry', record):
            cls.frames, cls.error = study.templates()
        cls.original = {(r['model']['kg'], r['profile']):r['model']
                        for r in study.read('project/posture-path.json')['cases']}
        cls.ledger = {(r['kg'], r['shape']):r for r in study.read('project/nine-ledger.json')['frames']}
        cls.boxes = study.read('project/nine-boxes.json')['layouts']['flat']['items']

    def test_lower_frame_moment_and_mass_split(self):
        self.assertLess(self.error, 1e-8)
        self.assertCountEqual(self.paths, self.ledger)
        self.assertEqual(len(self.paths), 9)
        for pack, archive in [('nominal', 'nine-pack'), ('allowance', 'nine-load')]:
            controls = [r for r in study.read(f'project/{archive}.json')['rows'] if r['pairKg']==8.56]
            for f, row in zip(self.frames[pack], controls, strict=True):
                key = row['kg'], row['shape']
                base, lines = self.original[key], self.paths[key]
                self.assertEqual(len(lines), 16)
                self.assertEqual(f.angle, base['flat'])
                self.assertEqual(f.fraction, .55)
                frame = self.ledger[key]['frameKg']
                self.assertAlmostEqual(f.gear - f.carried_above, 7.01 + frame)
                self.assertAlmostEqual(f.carried_above + .45*row['kg'], row['upperKg'])
                self.assertAlmostEqual(f.gear, row['gearKg'])
                y, z = base['lower']
                self.assertAlmostEqual(f.leg, -y*sin(f.angle)-z*cos(f.angle), places=12)
                length = sum(dist(a,b) for a,b in lines)
                weighted = sum((a[2]+b[2])*.5*dist(a,b) for a,b in lines)
                self.assertAlmostEqual(f.frame_moment, frame*weighted/length/1000, places=10)

    def test_individual_box_moments_and_heel(self):
        # Solve separately in mm by balancing the upper segment about the
        # joint. Use spring torque for its contribution to the floor reaction.
        for pack, kg in [('nominal', 3.2*.45359237), ('allowance', 2.5)]:
            masses = dict(power=kg, limiter=2.48, controller=.8, other=1.2, drive=1.42, brake=4.28)
            boxes = [(masses[r['key']], *r['centre'][1:]) for r in self.boxes]
            for f, key in zip(self.frames[pack], self.paths, strict=True):
                self.assertAlmostEqual(f.box_mass, sum(w for w, y, z in boxes))
                self.assertAlmostEqual(f.y*1000, sum(w*y for w, y, z in boxes))
                self.assertAlmostEqual(f.z*1000, sum(w*z for w, y, z in boxes))
                for body, height, plane in ((60, 1563, 195), (83.7, 1750, 153), (120, 1879, 125)):
                    extra = .45*body + self.ledger[key]['unassignedUpperKg']
                    def residual(a):
                        moment = extra*280*sin(a) + sum(
                            w*(y*sin(a)+(z-plane)*cos(a)) for w,y,z in boxes)
                        return 9.80665*moment - 300000*(a-f.angle)
                    a = bisect(residual, f.angle-.34, f.angle+.34, xtol=1e-14)
                    upper = 300000*(a-f.angle)/9.80665
                    lower = 1000*((.55*body+7.01)*f.leg + f.frame_moment)
                    expected = (upper+lower)/(body+f.gear) + height*25/640
                    self.assertAlmostEqual(f.margin(body, height, plane), expected, places=8)
                    self.assertLess(f.margin(body, height, plane+5), expected)
                    self.assertAlmostEqual(f.margin(body, height+64, plane)-expected, 2.5, places=8)


class Pairing(unittest.TestCase):
    def test_drawing_identity_and_union_over_offsets(self):
        # Require the same drawing to pass both tests at the same offset.
        # The second frame gives exact zero margins, which must fail.
        class Probe:
            def __init__(self, shift):
                self.shift = shift

            def margin(self, kg, stature, plane):
                return kg + stature/100 - plane + self.shift

        rows = [dict(kg=k, profile={'stature':h}, planeMm=p)
                for k,h,p in [(65,1500,90), (72,1800,90), (80,1700,90), (70,1700,95)]]
        # Margins on frame two at the closest offset are 0, 10, 17 and 2.
        # At +5 they are -5, 5, 12 and -3. At +10 they are -10, 0, 7 and -8.
        masks = {0:({1,2}, {2}), 5:({3}, {2}), 10:(set(), {2})}
        frames = [Probe(4), Probe(0)]
        d = study.evaluate(rows, frames, masks, 'paired')
        self.assertEqual((d['anyGearAndStance'], d['anyAllClear']), (3, 2))
        for off, failure, all_fail, viable, clear in [('0',1,0,1,1), ('5',2,1,2,1), ('10',3,2,1,0)]:
            result = d['offsets'][off]
            self.assertEqual((result['failAny'], result['failAll']), (failure, all_fail))
            self.assertEqual((result['gearAndStance'], result['allClear']), (viable, clear))
            self.assertEqual(result['maxSpreadMm'], 4)
        self.assertEqual(study.evaluate(rows, frames, masks, '60')['anyGearAndStance'], 0)
        self.assertEqual(study.evaluate(rows, frames, masks, '120')['anyAllClear'], 3)

    def test_report_scope_and_linked_masks(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(d['sources'], study.sources())
        survey = study.read('project/nine-depth-inputs.json')
        close = study.read('project/nine-depth-close.json')
        self.assertEqual(d['seed'], survey['seed'])
        self.assertEqual(d['drawings'], survey['drawings'])
        self.assertEqual((d['drawings'], d['controls'], d['frames']), (64, 25, 9))
        self.assertEqual(survey['massEndpoints'], {'60':0, '120':0})
        self.assertLess(d['maxErrorMm'], 1e-8)
        self.assertAlmostEqual(d['gearKg']['nominal'], 30.511495584)
        self.assertAlmostEqual(d['gearKg']['allowance'], 31.56)
        for k in ('loadedMotion', 'physicalFit', 'measuredHeel'):
            self.assertIsNone(d[k])
        self.assertCountEqual(d['cases'], ['nominal', 'allowance'])
        for pack, cases in d['cases'].items():
            self.assertCountEqual(cases, ['paired', '60', '120'])
            for mass, result in cases.items():
                with self.subTest(pack=pack, mass=mass):
                    offsets = result['offsets']
                    self.assertCountEqual(offsets, ('0', '5', '10'))
                    for k, row in offsets.items():
                        old = close['all']['all'][k]
                        gear, harness, union = (old[a]['either']['drawings']['lower']
                                                for a in ('equipment', 'harness', 'combined'))
                        self.assertEqual((row['gear'], row['harness']), (gear, harness))
                        self.assertTrue(0 <= row['failAll'] <= row['failAny'] <= 64)
                        self.assertEqual(row['minMm'] <= 0, row['failAny'] > 0)
                        self.assertTrue(64 - gear - row['failAny'] <= row['gearAndStance']
                                        <= 64 - max(gear, row['failAny']))
                        self.assertTrue(64 - union - row['failAny'] <= row['allClear']
                                        <= min(row['gearAndStance'], 64-union))
                    for k in ('gearAndStance', 'allClear'):
                        self.assertLessEqual(max(x[k] for x in offsets.values()),
                                             result['any' + k[0].upper() + k[1:]])
                    self.assertLessEqual(result['anyAllClear'], 64-27)
                    self.assertLessEqual(result['anyAllClear'], result['anyGearAndStance'])
                    self.assertLessEqual(result['anyGearAndStance'], 64-offsets['0']['failAny'])
                    for a, b in (('0','5'), ('5','10')):
                        self.assertLess(offsets[b]['minMm'], offsets[a]['minMm'])
                        for field in ('failAny', 'failAll'):
                            self.assertLessEqual(offsets[a][field], offsets[b][field])
