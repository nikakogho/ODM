"""Offline checks for the volume accounting and posed inert cube screen."""
import json
from math import pi
import subprocess
import unittest

from scripts import nine_reserve as study


SHAPES = ('short', 'middle', 'tall')
VIEWS = ('28','56','either','both')


class Geometry(unittest.TestCase):
    def test_oriented_boxes(self):
        code = study.WORKER.split('function run(p){')[0] + r"""
const strict=require('node:assert/strict');
const identity=[[1,0,0],[0,1,0],[0,0,1]];
const cube=(x,w=1)=>({center:[x,0,0],half:[w,w,w],axes:identity});
const check=(a,b,hit)=>{
  strict.equal(overlap(a,b),hit);
  strict.equal(overlap(b,a),hit);
};
check(cube(0),cube(2.1),false);
check(cube(0),cube(2),false);
check(cube(0),cube(1.9),true);
check(cube(0),cube(.4,.1),true);
// Two narrow rectangular boxes skewed in 3D. No face normal separates
// them. On (0,-1,1)/sqrt(2), perpendicular to both long axes, the radii
// are sqrt(2)/4 and (1+sqrt(3))/8, giving a contact distance near .695.
const h=Math.SQRT1_2,f=1/Math.sqrt(3),g=1/Math.sqrt(6);
const bar={center:[0,0,0],half:[3,.25,.25],axes:identity};
const tilted=d=>({center:[0,-h*d,h*d],half:[3,.25,.25],axes:[[f,f,f],[-h,h,0],[-g,-g,2*g]]});
check(bar,tilted(.8),false);
check(bar,tilted(.65),true);
// A very thin intersection at the centre without containing a vertex.
check(bar,{center:[0,0,0],half:[.1,3,.1],axes:identity},true);
const profiles=require('./project/rig-profiles').profiles;
const pose=require('./project/rig-poses').poses.find(p=>p.id==='right-turn');
for(const name of ['short','middle','tall']){
  const p=profiles.find(r=>r.id===name),pair=cubes(p,m.standing());
  strict.deepEqual(cubes(p,pose),pair);
  strict.equal(overlap(...pair),false);
  for(const box of pair){
    for(const v of box.half)strict.ok(Math.abs(2*v*p.stature/640-sideMm)<1e-9);
  }
}
"""
        payload = dict(tasks=[], turns=[], layout=[], sideMm=128.449)
        result = subprocess.run(['node','-e',code], cwd=study.ROOT, input=json.dumps(payload),
                                text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_intersection_requires_same_side_and_target_on_same_pose(self):
        def scenes():
            return [dict(hits=[],widthMm=500,excessMm=0) for _ in range(51)]
        coarse, fine = scenes(), scenes()
        left, right, gear = 'L / body / L hand', 'R / body / R hand', 'L / gear / 0'
        coarse[0]['hits'] = [left, left]
        fine[0]['hits'] = [right]
        coarse[26]['hits'] = [gear, right]
        fine[26]['hits'] = [gear]
        coarse[27]['hits'] = [left]
        fine[50]['hits'] = [left]
        data = dict(shape='shape',planeMm=155,centresMm=[[-200,0,0],[200,0,0]],spanMm=500)
        data.update({'28':coarse, '56':fine})
        p = dict(id='shape',stature=1700,hipWidth=340,waistWidth=320)
        views = study.row(p,data)['byMesh']
        self.assertEqual(views['both']['byName'], {gear:1})
        self.assertEqual(views['either']['byName'], {gear:1, left:3, right:2})
        self.assertEqual(views['either']['laterOnly'], [gear])
        self.assertEqual((views['either']['old'],views['either']['right']), (2,2))
        self.assertEqual((views['either']['poses'],views['either']['body'],views['either']['gear']), (4,4,1))
        fine.pop()
        with self.assertRaises(ValueError):
            study.row(p,data)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.volume = study.read('project/nine-volume.json')
        cls.shapes = {r['id']:r for r in study.read('project/rig-profiles.json')['profiles']}

    def test_volume_from_short_model(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        self.assertEqual(d['poses'], 51)
        self.assertCountEqual([r['shape'] for r in d['rows']], SHAPES)
        row, = [v for v in self.volume['rows'] if v['carriedM'] == 50]
        self.assertEqual(d['reserveL'], row['maxReserveL'])
        self.assertEqual(d['reserveL'], max(s['maxL'] for s in row['samples']))
        # Deduct two active spans from the carried inventory once. Purchased
        # excess has no place in the body-frame volume calculation.
        duty = study.read('project/nine-line-cost.json')
        active = min(r['minPaidM'] for r in duty['rows'])
        volume_mm3 = pi*(self.volume['diameterMm']/2)**2*(50-2*active)*1000
        self.assertAlmostEqual(d['reserveL'], volume_mm3/1e6)
        self.assertGreater(d['sideMm'], 0)
        self.assertAlmostEqual(2*d['sideMm']**3/1e6, d['reserveL'], places=10)
        for field in ('loadedMotion','physicalFit','materialResponse','installation'):
            self.assertIsNone(d[field])

    def test_metric_scale_and_mirror(self):
        side = self.data['sideMm']
        planes = study.read('project/nine-boxes.json')['planesMm']
        for row in self.data['rows']:
            p = self.shapes[row['shape']]
            self.assertEqual(row['planeMm'], planes[p['id']]+10)
            for k in ('stature','hipWidth','waistWidth'):
                self.assertEqual(row[k+'Mm'], p[k])
            scale = p['stature']/640
            start = max(p['hipWidth'],p['waistWidth'])/2 + 10*scale
            self.assertAlmostEqual(row['spanMm'], 2*(start+side))
            # A symmetric standing pose has its centre at the body's midline.
            self.assertAlmostEqual(row['standingExtraMm'], max(0,row['spanMm']-row['standingBodyMm']))
            for key, actual in [('bodyRangeMm','standingBodyMm'),('extraRangeMm','standingExtraMm')]:
                lo, hi = row[key]
                self.assertTrue(-1e-8 <= lo <= row[actual] <= hi)
            self.assertTrue(0 <= row['widerPoses'] <= 51)
            for centre, sign in zip(row['centresMm'], (-1,1), strict=True):
                expected = (sign*(start+side/2), 62*scale, -8*scale)
                for actual, target in zip(centre, expected, strict=True):
                    self.assertAlmostEqual(actual, target, places=8)

    def test_counts_by_pose(self):
        for row in self.data['rows']:
            self.assertCountEqual(row['byMesh'], VIEWS)
            for view in row['byMesh'].values():
                self.assertTrue(0 <= view['old'] <= 27 and 0 <= view['right'] <= 24)
                self.assertEqual(view['poses'], view['old']+view['right'])
                totals = [view[k] for k in ('body','harness','gear')]
                self.assertTrue(max(totals) <= view['poses'] <= sum(totals))
                self.assertTrue(set(view['standing']) <= set(view['byName']))
                for label, count in view['byName'].items():
                    side, category, _ = label.split(' / ', 2)
                    self.assertIn(side, ('L','R'))
                    self.assertIn(category, ('body','harness','gear'))
                    self.assertTrue(0 < count <= view[category])
                self.assertEqual(len(view['standing']), len(set(view['standing'])))
                self.assertEqual(set(view['laterOnly']), set(view['byName']) - set(view['standing']))
                self.assertEqual(set(view['persistent']), {k for k,v in view['byName'].items() if v == 51})
            coarse, fine, union, common = [row['byMesh'][k] for k in VIEWS]
            for label in set(coarse['byName']) | set(fine['byName']):
                self.assertEqual(coarse['byName'].get(label,0)+fine['byName'].get(label,0),
                                 union['byName'][label]+common['byName'].get(label,0))


if __name__ == '__main__':
    unittest.main()
