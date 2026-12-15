"""Independent pose and archive controls for the five front box elevations."""
from itertools import product
from pathlib import Path
import subprocess
import unittest

from scripts import nine_elevation as elevation


ROOT = Path(__file__).resolve().parents[1]
SHAPES = ('short','middle','tall')
VARIANTS = ('front-compact','front-wide')
FRAMES = ('pelvis','torso')
LEVELS = ('pelvis','original','mid','chest','shoulder')


class Geometry(unittest.TestCase):
    def test_heights_in_moving_frame(self):
        code = elevation.TRANSFORM + r"""
{
  const assert=require('node:assert/strict');
  const {profiles}=require('./project/rig-profiles'),{poses}=require('./project/rig-poses');
  const {reserveL}=require('./project/nine-follow.json');
  assert.throws(()=>elevated(profiles[0],'front-wide',reserveL,m.standing(),'pelvis','missing'));
  for(const p of profiles){
    const scale=640/p.stature;
    const heights={pelvis:0,original:62,mid:57+p.chestHeight*scale/2,
                   chest:57+p.chestHeight*scale,shoulder:57+p.shoulderHeight*scale};
    const near=Math.max(p.waistDepth,p.hipDepth,p.chestDepth)*scale/2+10;
    for(const variant of ['front-compact','front-wide'])for(const frame of ['pelvis','torso'])
    for(const litres of [reserveL,15])for(const q of [m.standing(),...poses]){
      const {spine}=m.shape(p,q);
      const [base]=follow.boxes(p,variant,litres,q,frame);
      for(const [level,y] of Object.entries(heights)){
        const b=elevated(p,variant,litres,q,frame,level);
        if(level==='original')assert.deepEqual(b,base);
        assert.deepEqual(b.half,base.half);
        assert.deepEqual(b.axes,base.axes);
        const z=near+base.half[2];
        const expected=frame==='torso'?spine.point(0,y-57,z):[0,y,z];
        assert.ok(m.len(m.sub(b.center,expected))<1e-10,[p.id,variant,frame,q.id,level].join(' '));
      }
    }
  }
}
"""
        result = subprocess.run(['node','-e',code], cwd=ROOT, timeout=30, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


class Archive(unittest.TestCase):
    def check_row(self, row, p):
        scale = 640/p['stature']
        heights = dict(pelvis=0, original=62, mid=57+p['chestHeight']*scale/2,
                       chest=57+p['chestHeight']*scale, shoulder=57+p['shoulderHeight']*scale)
        self.assertAlmostEqual(row['standingBox']['center'][1], heights[row['level']], places=10)
        hits = row['hitPoseIndices']
        self.assertEqual(set(hits['either']), set(hits['28']) | set(hits['56']))
        # Distinct labels in one pose can hit both meshes without a shared event.
        self.assertTrue(set(hits['both']) <= set(hits['28']) & set(hits['56']))
        for mesh,indices in hits.items():
            summary = row['byMesh'][mesh]
            self.assertEqual(indices, sorted(set(indices) & set(range(51))))
            self.assertEqual(summary['poses'], len(indices))
            self.assertEqual(summary['old'], sum(i < 27 for i in indices))
            self.assertEqual(summary['right'], sum(i >= 27 for i in indices))
            self.assertEqual(bool(summary['standing']), 0 in indices)

    def test_single_hit_excludes_one_variant(self):
        tests = [dict(variant=v,frame='torso',level='shoulder',litres=15) for v in VARIANTS]
        rows = [dict(t, shape=shape, byMesh={'either':{'poses':int(shape=='tall' and t==tests[1])}})
                for shape,t in product(SHAPES,tests)]
        self.assertEqual(elevation.survivors(tests,rows), tests[:1])

    def test_nominal_and_conditional_controls(self):
        report = elevation.read(elevation.OUTPUT)
        ref = elevation.read('project/nine-follow.json')
        profiles = {p['id']:p for p in elevation.read('project/rig-profiles.json')['profiles']}
        self.assertEqual(report['sources'], elevation.sources())
        self.assertEqual(report['reserveL'], ref['reserveL'])
        self.assertEqual(report['poses'], 51)
        for name in ('mounting','physicalFit','loadedMotion'):
            self.assertIsNone(report[name])
        rows = {(r['shape'],r['variant'],r['frame'],r['level'],r['litres']):r for r in report['rows']}
        self.assertEqual(len(rows), len(report['rows']))
        options = list(product(VARIANTS,FRAMES,LEVELS))
        expected = set()
        for litres,field in ((ref['reserveL'],'clearNominal'),(15,'clearLarger')):
            if not options:
                self.assertIsNone(report[field])
                break
            clear = []
            for v,f,h in options:
                clean = True
                for s in SHAPES:
                    key = (s,v,f,h,litres)
                    expected.add(key)
                    row = rows[key]
                    self.check_row(row, profiles[s])
                    hits = row['hitPoseIndices']
                    clean &= not hits['either']
                    if h=='original':
                        prior, = [r for r in ref['rows']
                                  if (r['shape'],r['variant'],r['frame'],r['litres']) == (s,v,f,litres)]
                        self.assertEqual(prior['byMesh'], row['byMesh'])
                        self.assertEqual(prior['hitPoseIndices'], hits)
                    if (s,v,'pelvis',h,litres) in rows:
                        fixed = rows[s,v,'pelvis',h,litres]
                        self.assertEqual(fixed['standingBox'], row['standingBox'])
                        for mesh in hits:
                            self.assertEqual(row['byMesh'][mesh]['standing'], fixed['byMesh'][mesh]['standing'])
                if clean:
                    clear.append((v,f,h))
            self.assertCountEqual(report[field], [dict(variant=v,frame=f,level=h,litres=litres)
                                                  for v,f,h in clear])
            options = clear
        self.assertEqual(set(rows), expected)
