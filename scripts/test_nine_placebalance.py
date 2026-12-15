"""Offline checks of the position, stance and geometry intersection."""
from dataclasses import replace
from hashlib import sha256
from itertools import product
from pathlib import Path
import unittest

from scripts import nine_placebalance as study
from scripts.nine_depth_stance import Frame


SHAPES = ('short','middle','tall')
WEIGHTS = (60,90,120)
PACKS = ('nominal','allowance')
EPS = 1e-8


def joint(values):
    return None if any(x is None for x in values) else max(values)


class Bounds(unittest.TestCase):
    frame = Frame(angle=.068,leg=-.018,frame_moment=.106,carried_above=20.01,
                  box_mass=19.81,y=4.276,z=-.625,gravity=9.80665,spring=300.,
                  limit=.349,gear=30.511495584,fraction=.55)

    def test_scan_each_tenth_including_positive_lower_moment(self):
        # A stance at 60 kg can have a positive lower moment. Check every
        # tick in the interval, without assuming a monotone heel margin.
        for moment,height,plane in [(.95,1550,170),(1.65,1610,165),(.106,1550,170),
                                    (-.6,1570,150),(.106,1400,170),(.106,1818,135)]:
            with self.subTest(moment=moment,height=height,plane=plane):
                f = replace(self.frame,frame_moment=moment)
                failed = [i for i in range(600,1201) if f.margin(i/10,height,plane)<=EPS]
                tick = 1+max(failed,default=599)
                self.assertEqual(study.bounds(f,height,plane),tick/10 if tick<=1200 else None)

    def test_exact_contact_is_not_clear(self):
        f = self.frame
        height = 1600 - f.margin(70.,1600,170)*640/25
        self.assertAlmostEqual(f.margin(70.,height,170),0.,places=10)
        self.assertGreater(f.margin(70.1,height,170),EPS)
        self.assertEqual(study.bounds(f,height,170),70.1)

    def test_reject_invalid_front_or_pitch(self):
        for f in (replace(self.frame,frame_moment=25.),replace(self.frame,spring=1.)):
            with self.assertRaises(ValueError):
                study.bounds(f,1550,170)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.old = study.read('project/nine-reserve-moment.json')
        cls.prior = {(r['shape'],r['kg'],r['pack']):r for r in cls.old['rows']}
        cls.placement = study.read('project/nine-place.json')
        cls.layouts = {(r['shape'],r['variant']):r for r in cls.placement['rows']}

    def test_inputs_and_scope(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        root = Path(__file__).resolve().parents[1]
        for name in ('project/nine-reserve-moment.json','project/nine-place.json',
                     'scripts/nine_placebalance.py'):
            self.assertEqual(d['sources'][name],sha256((root/name).read_bytes()).hexdigest())
        for field in ('reserveKg','residualKg'):
            self.assertAlmostEqual(d[field],self.old[field])
        self.assertAlmostEqual(d['reserveKg']+d['residualKg'],4.1)
        for field in ('physicalFit','loadedMotion'):
            self.assertIsNone(d[field])
        self.assertCountEqual([(r['shape'],r['variant']) for r in d['rows']],self.layouts.keys())

    def test_compare_all_moments_and_sampled_margins(self):
        for row in self.data['rows']:
            shape = row['shape']
            drawing = self.layouts[shape,row['variant']]
            self.assertEqual(row['planeMm'],drawing['planeMm'])
            z = sum(point[2] for point in drawing['centresMm'])/len(drawing['centresMm'])
            self.assertAlmostEqual(row['zMm'],z)
            self.assertCountEqual(row['cases'],PACKS)
            for pack,case in row['cases'].items():
                self.assertCountEqual([(f['frameShape'],f['frameKg']) for f in case['frames']],
                                      product(SHAPES,WEIGHTS))
                for f in case['frames']:
                    for kg,margin in zip(WEIGHTS,f['marginMm'],strict=True):
                        base = self.prior[shape,kg,pack]
                        self.assertEqual(row['planeMm'],base['planeMm'])
                        self.assertAlmostEqual(case['gearKg'],base['gearKg'])
                        same, = [b for b in base['frames'] if b['frameKg']==f['frameKg']
                                 and b['frameShape']==f['frameShape']]
                        shift = self.old['reserveKg']*(z-same['oldMm'])
                        self.assertAlmostEqual(1000*f['deltaKgM'],shift,places=8)
                        expected = same['beforeMm']+shift/(kg+base['gearKg'])
                        self.assertAlmostEqual(margin,expected,places=8)

    def test_same_variant_must_clear_all_conditions(self):
        for row in self.data['rows']:
            drawing = self.layouts[row['shape'],row['variant']]
            meshes = drawing['byMesh']
            self.assertCountEqual(meshes,('28','56','either','both'))
            indices = drawing['hitPoseIndices']
            hits = set(indices['28']) | set(indices['56'])
            self.assertEqual(len(hits),meshes['either']['poses'])
            self.assertEqual(row['oldHits'],sum(k<27 for k in hits))
            self.assertEqual(row['rightHits'],sum(k>=27 for k in hits))
            pose = not hits
            self.assertEqual(row['poseClear'],pose)
            for case in row['cases'].values():
                for frame in case['frames']:
                    kg = frame['minimumKg']
                    if kg is not None:
                        self.assertTrue(60<=kg<=120)
                        self.assertAlmostEqual(10*kg,round(10*kg))
                    self.assertEqual(kg is None,frame['marginMm'][-1]<=EPS)
                    if kg is not None:
                        for mass,margin in zip(WEIGHTS,frame['marginMm'],strict=True):
                            self.assertEqual(margin>EPS,mass>=kg)
                self.assertEqual(case['minimumKg'],joint([f['minimumKg'] for f in case['frames']]))
            minimum = joint([case['minimumKg'] for case in row['cases'].values()])
            self.assertEqual(row['minimumKg'],minimum)
            self.assertEqual(row['standingClear'],minimum==60)
            self.assertEqual(row['combinedClear'],pose and minimum==60)

    def test_summary_cannot_swap_variants_between_drawings(self):
        d = self.data
        self.assertEqual(d['sampleKg'],list(WEIGHTS))
        variants = ('sides','front-compact','front-wide','rear-compact','rear-wide')
        self.assertCountEqual(d['summary'],variants)
        winners = []
        for variant in variants:
            rows = [r for r in d['rows'] if r['variant']==variant]
            self.assertCountEqual([r['shape'] for r in rows],SHAPES)
            summary = d['summary'][variant]
            self.assertEqual(summary['minimumKg'],joint([r['minimumKg'] for r in rows]))
            for field in ('poseClear','standingClear','combinedClear'):
                self.assertEqual(summary[field],sum(r[field] for r in rows))
            if all(r['combinedClear'] for r in rows):
                winners.append(variant)
        self.assertEqual(d['winningVariants'],winners)
        self.assertEqual(winners,[])


if __name__=='__main__':
    unittest.main()
