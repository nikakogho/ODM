"""Check the stored occupancy comparison without rerunning the pose study."""
from hashlib import sha256
from itertools import product
import json
from math import pi
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SHAPES = ('short','middle','tall')
FRONT = ('front-compact','front-wide')
VARIANTS = ('sides',*FRONT,'rear-compact','rear-wide')
COUNTS = ('poses','body','gear','harness')


def read(name):
    return json.loads((ROOT/'project'/('nine-'+name+'.json')).read_bytes())


class SpaceScale(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read('space-scale')
        cls.levels = [l['name'] for l in cls.data['levels']]
        cls.lookup = {(r['shape'],r['variant'],r['size']):r for r in cls.data['rows']}

    def test_sources_and_cases(self):
        d = self.data
        pins = d['sources']
        self.assertTrue({'project/nine-place.json','project/nine-volume.json',
                         'project/nine-packspace-inputs.json','project/nine-packspace.json',
                         'scripts/nine_space_scale.py'} <= pins.keys())
        for name,digest in pins.items():
            self.assertEqual(sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        self.assertEqual((d['position'],d['poses']),('pelvis',51))
        for key in ('physicalFit','installedVolume','loadedMotion'):
            self.assertIsNone(d[key])
        self.assertCountEqual(self.lookup,product(SHAPES,VARIANTS,self.levels))
        self.assertEqual(len(self.lookup),len(d['rows']))

    def test_combined_volumes(self):
        # Independently scale total reserve by the stated litres per metre
        # divided by the ideal cylinder litres per metre at the same diameter.
        volume = read('volume')
        expected = {f"{r['carriedM']:g} m ideal":max(s['maxL'] for s in r['samples'])
                    for r in volume['rows']}
        nominal = expected['50 m ideal']
        self.assertAlmostEqual(nominal,4.238600921348018)
        self.assertEqual(nominal,read('place')['reserveL'])
        for item in read('packspace-inputs')['examples']:
            self.assertEqual(item['diameterMm'],volume['diameterMm'])
            per_metre = pi*(item['diameterMm']/2)**2/1000
            expected[item['name']] = nominal*item['litres']/(item['metres']*per_metre)
        expected['15 L control'] = 15.
        self.assertEqual(self.levels,sorted(expected,key=expected.get))
        for level in self.data['levels']:
            self.assertAlmostEqual(level['litres'],expected[level['name']],places=10)

    def check_control(self,reference,level):
        actual = self.lookup[reference['shape'],reference['variant'],level]
        either = reference['byMesh']['either']
        for field in COUNTS:
            self.assertEqual(actual[field],either[field],(actual,field))
        union = set(reference['hitPoseIndices']['28'])|set(reference['hitPoseIndices']['56'])
        self.assertEqual(actual['poses'],len(union))
        self.assertEqual(actual['standing'],bool(either['standing']))
        self.assertIs(actual['standing'],0 in union)

    def test_nominal_controls(self):
        original = read('place')['rows']
        self.assertCountEqual([(r['shape'],r['variant']) for r in original],product(SHAPES,VARIANTS))
        for r in original:
            self.check_control(r,'50 m ideal')

    def test_front_pelvis_controls(self):
        # The torso comparison shares the initial position but moves differently.
        rows = [r for r in read('follow')['rows'] if r['frame']=='pelvis' and r['litres']==15]
        self.assertCountEqual([(r['shape'],r['variant']) for r in rows],product(SHAPES,FRONT))
        for r in rows:
            self.check_control(r,'15 L control')

    def test_nested_counts(self):
        for shape,variant in product(SHAPES,VARIANTS):
            rows = [self.lookup[shape,variant,k] for k in self.levels]
            for key in ('standing',*COUNTS):
                hits = [r[key] for r in rows]
                self.assertEqual(hits,sorted(hits),(shape,variant,key))
            for row in rows:
                counts = [row[k] for k in ('body','gear','harness')]
                self.assertTrue(0 <= min(counts) <= max(counts) <= row['poses'] <= 51)
                self.assertLessEqual(row['poses'],sum(counts))
        groups = [[r for r in self.data['rows'] if r['size']==k] for k in self.levels]
        self.assertEqual([sum(r['poses'] for r in g) for g in groups],
                         [546,585,601,684,701,701,704])
        self.assertEqual([sum(r['standing'] for r in g) for g in groups],[9]*7)
        self.assertEqual(min(r['poses'] for r in self.data['rows']),31)


if __name__=='__main__':
    unittest.main()
