"""Check archived lower centres and every pelvis-mounted drawing independently."""
from itertools import product
from math import cos, hypot, sin
import unittest

from scripts import nine_lower_match as study


SHAPES = ('short','middle','tall')


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.models = {(r['profile'],r['kg']):r['model']
                      for r in study.read('project/posture-path.json')['cases']}

    def test_inputs_and_pre_frame_centre(self):
        self.assertEqual(self.data['sources'],study.sources())
        for key in ('loadedMotion','physicalFit'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([(r['shape'],r['kg']) for r in self.data['rows']],
                              product(SHAPES,(60,90,120)))
        for r in self.data['rows']:
            m = self.models[r['shape'],r['kg']]
            y,z = r['preMm']
            # Return the reported offset to the local COM-to-joint vector.
            a = m['flat']
            self.assertAlmostEqual(y*cos(a)+z*sin(a),-1000*m['lower'][0])
            self.assertAlmostEqual(z*cos(a)-y*sin(a),-1000*m['lower'][1])

    def test_pre_frame_centres_match_removed_stock_on_recorded_pairs(self):
        archive = study.read('project/nine-stock-moments.json')
        self.assertEqual(sum(r['recordings'] for r in self.data['rows']),10)
        for r in self.data['rows']:
            idx = r['shape'],r['kg']
            runs = [t for t in archive['rows'] if (t['shape'],t['kg'])==idx]
            self.assertEqual(r['recordings'],len(runs))
            if not runs:
                continue
            self.assertCountEqual([t['stepMs'] for t in runs],[.25,.5])
            angle = self.models[idx]['flat']
            for run in runs:
                a,b = run['original'],run['lighter']
                delta = a['lowerKg']-b['lowerKg']
                self.assertAlmostEqual(delta,archive['removedKg'])
                self.assertAlmostEqual(1000*(a['lowerKgM']-b['lowerKgM'])/delta,r['preMm'][1])
                def vertical(item):
                    _,y,z = item['lowerCentre']
                    return item['lowerKg']*(z*sin(angle)-y*cos(angle))
                self.assertAlmostEqual(1000*(vertical(a)-vertical(b))/delta,r['preMm'][0])

    def reference(self,shape):
        place = study.read('project/nine-place.json')
        heights = study.read('project/nine-elevation.json')['rows']
        large = study.read('project/nine-follow.json')['rows']
        raised = study.read('project/nine-raised-balance.json')['rows']
        control, = [r for r in raised if (r['shape'],r['kg'],r['pack'])==(shape,60,'nominal')]
        chest, = [r['standingBox'] for r in heights if r['shape']==shape and
                  (r['variant'],r['frame'],r['level'])==('front-compact','torso','chest')]
        # Recover the joint origin by matching the raised control to its drawing.
        scale = control['statureMm']/640
        oy = scale*chest['center'][1]-control['yMm']
        oz = scale*chest['center'][2]-control['zMm']
        result = {}
        base = {r['variant']:r for r in place['rows'] if r['shape']==shape}
        for variant,r in base.items():
            y,z = r['centresMm'][0][1:]
            self.assertTrue(all(v[1:]==[y,z] for v in r['centresMm']))
            result[variant,'original',place['reserveL']] = (
                y-oy,z-oz,r['boxes'][0]['half'][1]*scale,r['byMesh']['either']['poses'])
        for r in heights:
            if r['shape']==shape and r['frame']=='pelvis' and r['level']!='original':
                box = r['standingBox']
                _,y,z = box['center']
                result[r['variant'],r['level'],r['litres']] = (
                    y*scale-oy,z*scale-oz,box['half'][1]*scale,r['byMesh']['either']['poses'])
        for r in large:
            if r['shape']==shape and r['frame']=='pelvis' and r['litres']==15:
                # Larger boxes keep the same face nearest the body.
                v = r['variant']
                box = base[v]['boxes'][0]
                y,z = base[v]['centresMm'][0][1:]
                half = (15e6)**(1/3)/2
                depth = half/2 if v=='front-wide' else half
                result[v,'original',15] = (y-oy,z-oz-box['half'][2]*scale+depth,
                                            half,r['byMesh']['either']['poses'])
        self.assertEqual(len(result),15)
        return result

    def test_every_placement_and_lower_surface(self):
        refs = {shape:self.reference(shape) for shape in SHAPES}
        for r in self.data['rows']:
            ref = refs[r['shape']]
            py,pz = r['preMm']
            keys = [(c['variant'],c['level'],c['litres']) for c in r['cases']]
            self.assertCountEqual(keys,ref.keys())
            for key,c in zip(keys,r['cases'],strict=True):
                y,z,half,hits = ref[key]
                self.assertEqual(c['hits'],hits)
                self.assertGreater(hits,0)
                self.assertAlmostEqual(c['centreMm'][0],y)
                self.assertAlmostEqual(c['centreMm'][1],z)
                self.assertAlmostEqual(c['deltaMm'][0],y-py)
                self.assertAlmostEqual(c['deltaMm'][1],z-pz)
                self.assertAlmostEqual(c['distanceMm'],hypot(y-py,z-pz))
                self.assertAlmostEqual(c['lowestMm'],y-half)
            gap = min(y-half for y,z,half,hits in ref.values())-py
            self.assertGreater(gap,0)
            self.assertAlmostEqual(r['minVerticalGapMm'],gap)


if __name__=='__main__':
    unittest.main()
