"""Offline checks for equal reserves in five fixed virtual positions."""
from itertools import product
import json
from math import prod
from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
SHAPES = ('short', 'middle', 'tall')
VARIANTS = ('sides', 'front-compact', 'front-wide', 'rear-compact', 'rear-wide')


def read(name):
    return json.loads((ROOT/'project'/name).read_bytes())


def placements(profiles):
    code = r"""
const {boxes,variants}=require('./scripts/nine_place');
const profiles=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
require('node:assert/strict').throws(()=>boxes(profiles[0],'unknown'));
process.stdout.write(JSON.stringify(profiles.map(p=>
  Object.fromEntries(variants.map(v=>[v,boxes(p,v)])))));
"""
    result = subprocess.run(['node','-e',code], cwd=ROOT, text=True, check=True, timeout=30,
                            input=json.dumps(profiles), capture_output=True)
    return json.loads(result.stdout)


class Geometry(unittest.TestCase):
    def test_dimensions_and_offsets(self):
        originals = {p['id']:p for p in read('rig-profiles.json')['profiles']}
        profiles = [originals[k] for k in SHAPES]
        # Make each candidate depth the largest in turn.
        for k in ('waistDepth', 'hipDepth', 'chestDepth'):
            profiles.append(dict(originals['middle'], **{k:390, 'waistWidth':400}))
        stock, = [r for r in read('nine-volume.json')['rows'] if r['carriedM'] == 50]
        litres = max(s['maxL'] for s in stock['samples'])
        for p, layouts in zip(profiles, placements(profiles), strict=True):
            self.assertCountEqual(layouts, VARIANTS)
            mm = p['stature']/640
            depth = max(p[k] for k in ('waistDepth','hipDepth','chestDepth'))/2
            width = max(p['waistWidth'], p['hipWidth'])/2
            for variant, boxes in layouts.items():
                sides = variant == 'sides'
                self.assertEqual(len(boxes), 2 if sides else 1)
                self.assertAlmostEqual(sum(prod(box['half'])*(2*mm)**3 for box in boxes)/1e6,
                                       litres, places=11)
                for i, box in enumerate(boxes):
                    axes = box['axes']
                    for j,k in product(range(3), repeat=2):
                        self.assertAlmostEqual(sum(a*b for a,b in zip(axes[j], axes[k], strict=True)),
                                               int(j==k), places=12)
                    half = [r*mm for r in box['half']]
                    self.assertGreater(min(half), 0)
                    x,y,z = [u*mm for u in box['center']]
                    self.assertAlmostEqual(y, 62*mm, places=10)
                    if sides:
                        self.assertEqual(half, [half[0]]*3)
                        self.assertAlmostEqual((2*i-1)*x-half[0], width+10*mm, places=10)
                        self.assertAlmostEqual(z, -8*mm, places=10)
                    else:
                        self.assertEqual(x, 0)
                        self.assertEqual(axes, [[1,0,0],[0,1,0],[0,0,1]])
                        sign = 1 if variant.startswith('front') else -1
                        self.assertAlmostEqual(sign*z-half[2], depth+10*mm, places=10)
                        factor = 2 if variant.endswith('wide') else 1
                        self.assertEqual((half[0], half[2]), (half[1]*factor, half[1]/factor))


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts import nine_place as study
        cls.study = study
        cls.data = study.read(study.OUTPUT)
        cls.prior = {r['shape']:r for r in read('nine-reserve.json')['rows']}
        cls.profiles = {p['id']:p for p in read('rig-profiles.json')['profiles']}

    def test_frozen_positions(self):
        self.assertEqual(self.data['sources'], self.study.sources())
        self.assertEqual(self.data['poses'], 51)
        self.assertEqual(self.data['reserveL'], read('nine-reserve.json')['reserveL'])
        for key in ('mounting','loadedMotion','physicalFit'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([(r['shape'],r['variant']) for r in self.data['rows']],
                              product(SHAPES, VARIANTS))
        expected = dict(zip(SHAPES, placements([self.profiles[k] for k in SHAPES]), strict=True))
        for row in self.data['rows']:
            shape, variant = row['shape'], row['variant']
            self.assertEqual(row['planeMm'], self.prior[shape]['planeMm'])
            self.assertEqual(row['boxes'], expected[shape][variant])
            mm = self.profiles[shape]['stature']/640
            for box, centre in zip(row['boxes'], row['centresMm'], strict=True):
                for x,z in zip(box['center'], centre, strict=True):
                    self.assertAlmostEqual(x*mm, z, places=9)

    def test_prior_side_reproduction(self):
        for row in self.data['rows']:
            if row['variant'] != 'sides':
                continue
            old = self.prior[row['shape']]
            self.assertEqual(row['byMesh'], old['byMesh'])
            for a,b in zip(row['centresMm'], old['centresMm'], strict=True):
                for x,y in zip(a,b,strict=True):
                    self.assertAlmostEqual(x, y, places=9)

    def test_mesh_and_pose_counts(self):
        for row in self.data['rows']:
            views = row['byMesh']
            self.assertCountEqual(views, ('28','56','either','both'))
            for v in views.values():
                self.assertTrue(0 <= v['old'] <= 27 and 0 <= v['right'] <= 24)
                self.assertEqual(v['poses'], v['old']+v['right'])
                counts = [v[k] for k in ('gear','harness','body')]
                self.assertTrue(max(counts) <= v['poses'] <= sum(counts))
                self.assertEqual(set(v['laterOnly']), set(v['byName'])-set(v['standing']))
                self.assertEqual(set(v['persistent']), {k for k,n in v['byName'].items() if n==51})
            for key in ('poses','old','right','gear','body','harness'):
                a,b = views['28'][key], views['56'][key]
                self.assertLessEqual(views['both'][key], min(a,b))
                self.assertGreaterEqual(views['either'][key], max(a,b))
            a,b,union,both = [views[k]['byName'] for k in ('28','56','either','both')]
            self.assertEqual(set(union), set(a)|set(b))
            for label,n in union.items():
                self.assertEqual(n+both.get(label,0), a.get(label,0)+b.get(label,0))

    def test_pose_sets_and_transfer_between_drawings(self):
        clear = set(VARIANTS)
        for row in self.data['rows']:
            poses = row['hitPoseIndices']
            for mesh, v in row['byMesh'].items():
                indices = poses[mesh]
                self.assertEqual(indices, sorted(set(indices)))
                self.assertTrue(set(indices) <= set(range(51)))
                self.assertEqual(0 in indices, bool(v['standing']))
                self.assertEqual(len(indices), v['poses'])
                self.assertEqual(sum(i < 27 for i in indices), v['old'])
            self.assertEqual(set(poses['either']), set(poses['28'])|set(poses['56']))
            # Both meshes can report hits on a pose yet disagree on the part.
            self.assertTrue(set(poses['both']) <= set(poses['28']) & set(poses['56']))
            if poses['either']:
                clear.discard(row['variant'])
        self.assertCountEqual(self.data['clearAcrossDrawings'], clear)


if __name__ == '__main__':
    unittest.main()
