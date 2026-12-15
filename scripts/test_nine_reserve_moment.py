"""Offline controls for moving the stored allowance at fixed total gear mass."""
from dataclasses import replace
from hashlib import sha256
from itertools import product
from math import cos, pi, sin
from pathlib import Path
import unittest

from scripts import nine_reserve_moment as study
from scripts.nine_depth_stance import Frame


SHAPES = ('short','middle','tall')
WEIGHTS = (60,90,120)
PACKS = ('nominal','allowance')


class Synthetic(unittest.TestCase):
    frame = Frame(angle=.068, leg=-.018, frame_moment=.106, carried_above=20.01,
                  box_mass=19.81, y=4.276, z=-.625, gravity=9.80665,
                  spring=300., limit=.349, gear=30.511495584, fraction=.55)

    def test_same_place_and_empty_reserve_are_controls(self):
        f = self.frame
        self.assertEqual(study.change(f,1.,f.leg),f)
        self.assertEqual(study.change(f,0.,-.022),f)

    def test_reject_invalid_or_excess_transfer(self):
        for kg,z in [(-.1,0.),(4.101,0.),(float('nan'),0.),(1.,float('inf'))]:
            with self.assertRaises(ValueError):
                study.change(self.frame,kg,z)

    def test_signed_transfer_preserves_gear_and_upper_segment(self):
        f = self.frame
        for z in (-.025,-.014):
            moved = study.change(f,2.,z)
            self.assertEqual(replace(moved,frame_moment=f.frame_moment),f)
            # Remove two kg at the original projected centre, then add
            # it once at the new position. Body and frame stay unchanged.
            expected = f.frame_moment - 2*f.leg + 2*z
            self.assertAlmostEqual(moved.frame_moment,expected)
            for kg in WEIGHTS:
                before = f.margin(kg,1640,155)
                after = moved.margin(kg,1640,155)
                self.assertAlmostEqual((after-before)*(kg+f.gear),2000*(z-f.leg),places=9)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = {(r['shape'],r['kg'],r['pack']):r for r in cls.data['rows']}

    def test_identity_and_mass_conservation(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        key = 'scripts/nine_reserve_moment.py'
        self.assertEqual(d['sources'][key],sha256((Path(__file__).resolve().parents[1]/key).read_bytes()).hexdigest())
        ledger = study.read('project/layout-split.json')['ledger']
        self.assertGreater(d['reserveKg'],0.)
        self.assertGreater(d['residualKg'],0.)
        self.assertAlmostEqual(d['reserveKg']+d['residualKg'],ledger['lineKg'])
        self.assertEqual(ledger['lineKg'],4.1)
        geometry = study.read('project/nine-reserve.json')
        diameter = study.read('project/nine-volume.json')['diameterMm']/1000
        volume_m3 = geometry['reserveL']/1000
        self.assertAlmostEqual(d['reserveKg'],.082*volume_m3/(pi*(diameter/2)**2))
        for key in ('loadedMotion','physicalFit'):
            self.assertIsNone(d[key])

    def test_complete_grid_and_first_moments(self):
        self.assertCountEqual([(r['shape'],r['kg'],r['pack']) for r in self.data['rows']],
                              product(SHAPES,WEIGHTS,PACKS))
        heights = {p['id']:p['stature'] for p in study.read('project/rig-profiles.json')['profiles']}
        positions = {}
        for item in study.read('project/posture-path.json')['cases']:
            model = item['model']
            y,z = model['lower']
            angle = model['flat']
            positions[item['profile'],model['kg']] = -1000*(y*sin(angle)+z*cos(angle))
        self.assertCountEqual(positions,product(SHAPES,WEIGHTS))
        for (shape,kg,pack),row in self.rows.items():
            self.assertEqual(heights[shape],row['statureMm'])
            self.assertAlmostEqual(row['zMm'],-heights[shape]/80)
            self.assertAlmostEqual(row['gearKg'],30.511495584 if pack=='nominal' else 31.56)
            self.assertCountEqual([(f['frameShape'],f['frameKg']) for f in row['frames']],
                                  product(SHAPES,WEIGHTS))
            for f in row['frames']:
                key = (f['frameShape'],f['frameKg'])
                self.assertAlmostEqual(positions[key],f['oldMm'],places=8)
                shift = (row['zMm']-f['oldMm'])*self.data['reserveKg']
                self.assertAlmostEqual(1000*f['deltaKgM'],shift,places=8)
                observed = (f['afterMm']-f['beforeMm'])*(kg+row['gearKg'])
                self.assertAlmostEqual(observed,shift,places=8)

    def test_unchanged_unloaded_heel_controls(self):
        # Compare the same unpowered flat-foot screen, never the later
        # tensioned stance or another drawing's reference frame.
        checked = []
        for study_name in ('nine-row-frame','nine-row-heavy','nine-tall'):
            prior = study.read('project/'+study_name+'.json')
            shape = prior['shape']
            plane = 155 if shape=='short' else 160
            for old in prior['rows']:
                if (old['order'],old['stepMm'],old['planeMm'])!=('LBD',10,plane):
                    continue
                kg = old.get('kg',prior.get('kg'))
                row = self.rows[shape,kg,'nominal']
                same, = [f for f in row['frames'] if (f['frameShape'],f['frameKg'])==(shape,kg)]
                self.assertAlmostEqual(same['beforeMm'],old['heelMm'],places=7)
                checked.append((shape,kg))
        self.assertCountEqual(checked,product(('short','tall'),(60,120)))

    def test_same_rear_position_as_geometry(self):
        reference = study.read('project/nine-reserve.json')['rows']
        self.assertCountEqual([r['shape'] for r in reference],SHAPES)
        for r in reference:
            left,right = r['centresMm']
            self.assertEqual(left[0],-right[0])
            self.assertEqual(left[1:],right[1:])
            for kg,pack in product(WEIGHTS,PACKS):
                row = self.rows[r['shape'],kg,pack]
                self.assertAlmostEqual(row['zMm'],left[2])


if __name__=='__main__':
    unittest.main()
