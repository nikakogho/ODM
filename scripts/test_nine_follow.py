"""Check front envelope scaling and rigid motion without rerunning the survey."""
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess
import unittest

from scripts import nine_follow as follow


ROOT = Path(__file__).resolve().parents[1]
PRELUDE = r"""
const assert=require('node:assert/strict');
const {boxes}=require('./scripts/nine_follow');
const place=require('./scripts/nine_place');
const m=require('./desk/rig-model'),carried=require('./desk/carried');
const {reserveL}=require('./project/nine-place.json');
const {profiles}=require('./project/rig-profiles'),{poses}=require('./project/rig-poses');
const standing=m.standing();
function close(a,b){
  assert.equal(a.length,b.length);
  a.forEach((v,i)=>assert.ok(Math.abs(v-b[i])<1e-10,[a,b].join(' vs ')));
}
"""


class Geometry(unittest.TestCase):
    def check_js(self, code):
        result = subprocess.run(['node', '-e', PRELUDE + code], cwd=ROOT, text=True,
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_control_and_size(self):
        self.check_js(r"""
for(const p of profiles)for(const variant of ['front-compact','front-wide']){
  const control=place.boxes(p,variant);
  for(const frame of ['pelvis','torso']){
    assert.deepEqual(boxes(p,variant,reserveL,standing,frame),control);
  }
  const mm=p.stature/640;
  const near=Math.max(p.waistDepth,p.chestDepth,p.hipDepth)/2/mm+10;
  for(const litres of [reserveL,15]){
    const fixed=boxes(p,variant,litres,standing,'pelvis');
    assert.equal(fixed.length,1);
    assert.deepEqual(boxes(p,variant,litres,standing,'torso'),fixed);
    const [b]=fixed, edge=Math.cbrt(litres*1e6)/mm;
    close(b.half,variant==='front-wide'?[edge,edge/2,edge/4]:[edge/2,edge/2,edge/2]);
    close([b.half.reduce((v,h)=>v*2*h*mm,1)/1e6],[litres]);
    close(carried.world(b,[0,0,-b.half[2]]),[0,62,near]);
  }
}
""")

    def test_corner_motion(self):
        self.check_js(r"""
const signs=[-1,1];
for(const p of profiles)for(const variant of ['front-compact','front-wide'])
for(const litres of [reserveL,15]){
  const fixed=boxes(p,variant,litres,standing,'pelvis');
  for(const pose of poses){
    assert.deepEqual(boxes(p,variant,litres,pose,'pelvis'),fixed);
    const {spine}=m.shape(p,pose);
    const [b]=boxes(p,variant,litres,pose,'torso');
    assert.deepEqual(b.half,fixed[0].half);
    for(const i of signs)for(const j of signs)for(const k of signs){
      const point=b.half.map((v,d)=>v*[i,j,k][d]);
      const [x,y,z]=carried.world(fixed[0],point);
      const expected=spine.point(x,y-57,z);
      close(carried.world(b,point),expected);
      close(carried.local(b,expected),point);
    }
  }
}
""")

    def test_unsupported_inputs(self):
        self.check_js(r"""
const p=profiles[0];
assert.throws(()=>boxes(p,'rear-wide',reserveL,standing,'pelvis'));
assert.throws(()=>boxes(p,'front-wide',reserveL,standing,'unknown'));
for(const litres of [0,NaN,'15',14.999])
  assert.throws(()=>boxes(p,'front-wide',litres,standing,'torso'));
""")


class Archive(unittest.TestCase):
    def test_labels_follow_their_pose(self):
        self.assertEqual(follow.changes([{'a','b'}, {'c'}], [{'c','b'}, {'a'}]), {
            'removed': {'a':[0], 'c':[1]}, 'shared': {'b':[0]}, 'added': {'c':[0], 'a':[1]}})
        with self.assertRaises(ValueError):
            follow.changes([set()], [])

    def test_paired_replay(self):
        report = follow.read(follow.OUTPUT)
        control = follow.read('project/nine-place.json')
        self.assertEqual(report['sources'], follow.sources())
        self.assertEqual(report['reserveL'], control['reserveL'])
        self.assertEqual(report['poses'], 51)
        for field in ('mounting', 'loadedMotion', 'physicalFit'):
            self.assertIsNone(report[field])
        rows = {(r['shape'],r['variant'],r['litres'],r['frame']):r for r in report['rows']}
        self.assertEqual(len(report['rows']), 24)
        for shape,variant,litres in product(('short','middle','tall'), ('front-compact','front-wide'),
                                           (control['reserveL'],15)):
            pelvis = rows[shape,variant,litres,'pelvis']
            torso = rows[shape,variant,litres,'torso']
            if litres == control['reserveL']:
                ref, = [r for r in control['rows'] if (r['shape'],r['variant']) == (shape,variant)]
                for key in ('byMesh','hitPoseIndices'):
                    self.assertEqual(pelvis[key], ref[key])
            # Reconstruct both event streams independently from the paired differences.
            before, after = {}, {}
            for mesh in ('28','56'):
                delta = torso['versusPelvis'][mesh]
                removed,shared,added = [
                    {(i,label) for label,indices in delta[k].items() for i in indices}
                    for k in ('removed','shared','added')]
                self.assertFalse((removed & shared) | (shared & added) | (removed & added))
                self.assertTrue(all(0 < i < 51 for i,_ in removed | added))
                before[mesh], after[mesh] = removed | shared, added | shared
            for row,views in ((pelvis,before),(torso,after)):
                views.update(either=views['28'] | views['56'], both=views['28'] & views['56'])
                for mesh,events in views.items():
                    indices = sorted({i for i,_ in events})
                    summary = row['byMesh'][mesh]
                    self.assertEqual(row['hitPoseIndices'][mesh], indices)
                    self.assertEqual(summary['standing'], sorted(k for i,k in events if i == 0))
                    self.assertEqual(summary['byName'], dict(Counter(k for _,k in events)))
                    self.assertEqual(summary['poses'], len(indices))
                    for kind in ('body','harness','gear'):
                        self.assertEqual(summary[kind], len({i for i,k in events if k.split(' / ')[1]==kind}))
