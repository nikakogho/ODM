"""Offline regression for a lower-segment inventory sensitivity."""
from dataclasses import replace
from hashlib import sha256
from itertools import product
from pathlib import Path
import unittest

from scripts import nine_stock as study
from scripts.nine_depth_stance import Frame


class LowerSegment(unittest.TestCase):
    frame = Frame(angle=.068, leg=-.018, frame_moment=.106,
                  carried_above=20.01, box_mass=19.81, y=4.276, z=-.625,
                  gravity=9.80665, spring=300., limit=.349,
                  gear=30.511495584, fraction=.55)

    def test_only_lower_mass_and_moment_change(self):
        f = self.frame
        self.assertEqual(study.change(f,0.),f)
        for delta in (-.35096,-.82):
            changed = study.change(f,delta)
            self.assertAlmostEqual(changed.gear-f.gear,delta)
            self.assertAlmostEqual(changed.frame_moment-f.frame_moment,delta*f.leg)
            self.assertEqual(replace(changed,gear=f.gear,frame_moment=f.frame_moment),f)

    def test_invalid_mass(self):
        for delta in (-7.01,-50.,float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                study.change(self.frame,delta)

    def test_moment_from_original_margin(self):
        # Remove the heel offset before converting a margin back to
        # signed first moment. The torso's contribution then cancels.
        for kg, height, plane in [(60,1555,170),(120,1818,135)]:
            f = self.frame
            heel = height*25/640
            before = (f.margin(kg,height,plane)-heel)*(kg+f.gear)/1000
            for delta in (-.35096,-.82):
                after = study.change(f,delta)
                predicted = 1000*(before+delta*f.leg)/(kg+f.gear+delta)
                self.assertAlmostEqual(after.margin(kg,height,plane)-heel,predicted,places=10)

    def test_reduced_mass_is_not_automatically_a_standing_gain(self):
        f = self.frame
        # Place the old heel at exact contact on this synthetic drawing.
        height = 1600-f.margin(60,1600,170)*640/25
        self.assertAlmostEqual(f.margin(60,height,170),0.,places=9)
        self.assertLess(study.change(f,-.82).margin(60,height,170),0.)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = {r['stockM']:r for r in cls.data['rows']}

    def test_inputs_and_limits(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        root = Path(__file__).resolve().parents[1]
        for path in ('project/nine-hip-joint.json','scripts/nine_stock.py'):
            self.assertEqual(d['sources'][path],sha256((root/path).read_bytes()).hexdigest())
        self.assertEqual((d['drawings'],d['geometryClear']),(128,116))
        self.assertEqual(d['wearerKg'],[60,120])
        self.assertEqual(d['kgPerM'],.082)
        for key in ('physicalFit','loadedMotion','requiredM'):
            self.assertIsNone(d[key])

    def test_reproduce_original_intersection(self):
        baseline = self.rows[50]
        prior = [r for r in study.read('project/nine-hip-joint.json')['rows'] if r['variant']=='bow']
        self.assertCountEqual([r['group'] for r in prior],('original','next'))
        self.assertEqual(sum(r['geometryClear'] for r in prior),self.data['geometryClear'])
        for key in ('nominal','allowance','both'):
            self.assertEqual(baseline[key],sum(r['cases'][key]['allClear'] for r in prior))
        self.assertEqual((baseline['both'],baseline['gained'],baseline['lost']),(108,0,0))

    def test_motion_controls_preserve_stops_and_count_line_once(self):
        records = self.data['referenceRuns']
        self.assertCountEqual([(r['kg'],r['shape'],r['dt']) for r in records],
                              product((60,120),('short','tall'),(.00025,.0005)))
        for r in records:
            lower = r['lowerGearKg']-r['frameKg']
            self.assertAlmostEqual(lower-2.11-.80,4.10)
            self.assertAlmostEqual(r['gearKg'],r['lowerGearKg']+r['upperGearKg'])
            self.assertAlmostEqual(r['gearKg'],self.rows[50]['gearKg']['nominal'])
            if (r['kg'],r['shape']) == (120,'tall'):
                self.assertEqual(r['stop'],'No unique final equilibrium')
            else:
                self.assertIsNone(r['stop'])

    def test_mass_deltas_and_set_accounting(self):
        self.assertCountEqual([r['stockM'] for r in self.data['rows']],(50,45.72,40))
        n = self.data['geometryClear']
        base = self.rows[50]['both']
        for stock,row in self.rows.items():
            self.assertAlmostEqual(row['deltaKg'],(stock-50)*.082,places=9)
            self.assertAlmostEqual(row['lineKg'],stock*.082,places=9)
            for pack,total in [('nominal',30.511495584),('allowance',31.56)]:
                self.assertAlmostEqual(row['gearKg'][pack]-row['lineKg'],total-4.10)
            a,b,both = (row[k] for k in ('nominal','allowance','both'))
            self.assertTrue(max(0,a+b-n) <= both <= min(a,b) <= max(a,b) <= n)
            self.assertEqual(both,base+row['gained']-row['lost'])
            self.assertTrue(0 <= row['gained'] <= n-base)
            self.assertTrue(0 <= row['lost'] <= base)

    def test_reduced_lower_allowance_does_not_recover_any_drawing(self):
        for stock, expected in [(45.72,(115,108,108,0,0)),(40,(114,107,107,0,1))]:
            self.assertEqual(tuple(self.rows[stock][k] for k in
                                   ('nominal','allowance','both','gained','lost')),expected)


if __name__=='__main__':
    unittest.main()
