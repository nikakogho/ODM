"""Analytic tube fixtures and offline checks of the direct classification field."""
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
SETUP = r"""
const assert=require('node:assert/strict');
const {classify}=require('./scripts/nine_direct_field');
const {surface}=require('./desk/rig-model');
function tube(rows){
  const v=surface('test','Body','gray',rows,true);
  return (p,expected)=>assert.equal(classify(v,rows[0].length,p),expected,JSON.stringify(p));
}
function ring(z,r=1){
  return [[-r,-r,z],[r,-r,z],[r,r,z],[-r,r,z]];
}
"""


class Tubes(unittest.TestCase):
    def fixture(self,code):
        p = subprocess.run(['node','-e',SETUP+code],cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_missing_faces_are_rejected(self):
        self.fixture(r"""
const v=surface('test','Body','gray',[ring(-1),ring(1)],true);
assert.throws(()=>classify(v,3,[0,0,0]));
assert.throws(()=>classify({...v,indices:v.indices.slice(3)},4,[0,0,0]));
""")

    def test_faces_edges_and_caps(self):
        self.fixture(r"""
const check=tube([ring(-1),ring(1)]);
for(const k of [0,1,2])for(const sign of [-1,1]){
  const p=[.135,.241,-.364];
  p[k]=sign;
  check(p,'unresolved');
  p[k]=sign*.9999;
  check(p,'inside');
  p[k]=sign*1.0001;
  check(p,'outside');
  p[k]=p[(k+1)%3]=sign;
  check(p,'unresolved');
}
for(const corner of [...ring(-1),...ring(1)])check(corner,'unresolved');
""")

    def test_ambiguous_axis_rays(self):
        self.fixture(r"""
// Every axial ray from the centre meets a shared triangle diagonal.
for(const rows of [[ring(-1),ring(1)],[ring(-1).reverse(),ring(1).reverse()]]){
  const check=tube(rows);
  check([0,0,0],'inside');
  for(const k of [0,1,2]){
    const p=[0,0,0];
    p[k]=1;
    check(p,'unresolved');
    p[k]=-1.125;
    check(p,'outside');
  }
}
// The first sheared fallback also hits a corner here. A single valid ray
// cannot establish a classification, so the cell must remain excluded.
const corners=z=>ring(z).map(([x,y,z])=>[x,.347*y,z]);
tube([corners(-.589),corners(.589)])([0,0,0],'unresolved');
""")

    def test_slanted_prism(self):
        self.fixture(r"""
// A shear preserves which side of the original planes each point lies on.
const map=([x,y,z])=>[8+x+1.2*z,9+y-.3*x,4+.6*z];
const check=tube([ring(-1),ring(1)].map(r=>r.map(map)));
const points=[-1.4,-.9,-.4,-.1,.1,.4,.9,1.4];
for(const x of points)for(const y of points)for(const z of points){
  check(map([x,y,z]),Math.max(Math.abs(x),Math.abs(y),Math.abs(z))<1?'inside':'outside');
}
check(map([.2,-.3,-1]),'unresolved');
""")

    def test_constricted_middle(self):
        self.fixture(r"""
// The middle cross-section is smaller than the overall bounding box.
const check=tube([ring(-1),ring(0,.5),ring(1)]);
check([.75,.2,0],'outside');
check([.45,.2,0],'inside');
check([.5,.2,0],'unresolved');
for(const z of [-.9,.9])check([.75,.2,z],'inside');
""")

    def test_cached_rows_on_a_tiny_standing_grid(self):
        self.fixture(r"""
const model=require('./desk/rig-model');
const {run}=require('./scripts/nine_direct_field');
const profile=require('./project/rig-profiles.json').profiles.find(p=>p.id==='middle');
const n=12,dims=[11,3,3],mm=profile.stature/640,step=10;
const originMm=[0,-57*mm,20*mm],stepMm=step*mm;
const indices=Array.from({length:99},(_,i)=>i);
const result=run({profile,poses:[null],n,dims,originMm,stepMm,indices});
const g=model.shape(profile,model.standing());
const body=model.figure(g,n,.5,true).body;
const expected={inside:0,outside:0,unresolved:0};
const sets={inside:new Set(),unresolved:new Set(),eligible:new Set()};
for(const part of body){
  const positions=part.positions.map((v,i)=>(v-(i%3===2?20:0))/step+dims[i%3]/2);
  const coordinates=dims.map((_,k)=>positions.filter((v,i)=>i%3===k));
  for(const index of indices){
    const cell=[index%11,Math.floor(index/11)%3,Math.floor(index/33)];
    if(cell.some((x,k)=>Math.min(...coordinates[k])>x+1e-7 ||
                         Math.max(...coordinates[k])<x+1-1e-7))continue;
    const status=classify({positions,indices:part.indices},n,cell.map(x=>x+.5));
    expected[status]++;
    sets.eligible.add(index);
    if(status!=='outside')sets[status].add(index);
  }
}
assert.ok(expected.inside>0 && expected.outside>0);
assert.deepEqual(result.counts,expected);
for(const k in sets)assert.deepEqual(result[k],[...sets[k]].sort((a,b)=>a-b));
""")


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT/'project/nine-direct-field.json').read_bytes())
        cls.ref = json.loads((ROOT/'project/nine-free-frames.json').read_bytes())

    def test_exclusion_union(self):
        for k in ('project/nine-free-frames.json','scripts/nine_direct_field.py','scripts/nine_direct_field.js'):
            self.assertEqual(self.data['sources'][k],sha256((ROOT/k).read_bytes()).hexdigest())
        for k in ('physicalFit','actualPacking','loadedMotion'):
            self.assertIsNone(self.data[k])
        for k in ('dims','stepMm','gridPoses','surfaceHex'):
            self.assertEqual(self.data[k],self.ref[k])
        self.assertEqual(self.data['gridPoses'],7912)
        self.assertEqual(self.data['priorBlockedHex'],self.ref['blockedHex'])
        surface,old,inside,unresolved,blocked = (int(self.data[k+'Hex'],16)
            for k in ('surface','priorBlocked','inside','unresolved','blocked'))
        self.assertLessEqual(old.bit_length(),prod(self.data['dims']))
        self.assertFalse(surface & ~old)
        self.assertFalse((inside | unresolved) & surface)
        self.assertFalse((inside | unresolved) & ~old)
        self.assertFalse(inside & unresolved)
        self.assertEqual(blocked,surface | inside | unresolved)
        self.assertFalse(blocked & ~old)
        self.assertEqual((old & ~blocked).bit_count(),(old ^ surface).bit_count()-
                         (inside | unresolved).bit_count())
        expected = dict(surface=surface.bit_count(),blocked=blocked.bit_count(),
                        inside=inside.bit_count(),unresolved=unresolved.bit_count(),
                        candidates=(old & ~surface).bit_count(),released=(old & ~blocked).bit_count(),
                        open=prod(self.data['dims'])-blocked.bit_count())
        self.assertEqual(expected['candidates'],3244)
        for key,value in expected.items():
            self.assertEqual(self.data['summary'][key],value)

    def test_per_shape_coverage(self):
        baseline = json.loads((ROOT/'project/nine-band-pair.json').read_bytes())
        surface = int(self.ref['surfaceHex'],16)
        self.assertCountEqual(self.data['byShape'],baseline['individual'])
        for shape,v in self.data['byShape'].items():
            old = int(baseline['individual'][shape],16)
            added = int(self.ref['additions'][shape]['blockedHex'],16)
            self.assertEqual(v['eligible'],((old|added) & ~surface).bit_count())
            self.assertEqual(v['eligible'],v['inside']+v['unresolved']+v['outsideOnly'])
            self.assertLessEqual(v['both'],v['inside'])
            for k in ('eligible','inside','unresolved'):
                values = [r[k] for r in self.data['rows'] if r['shape']==shape]
                distinct = v[k]+(v['both'] if k=='unresolved' else 0)
                self.assertTrue(max(values)<=distinct<=sum(values))

    def test_each_drawing_and_resolution(self):
        rows = self.data['rows']
        self.assertCountEqual([(r['shape'],r['n']) for r in rows],
                              [(s,n) for s in ('short','middle','tall') for n in (28,56)])
        for row in rows:
            self.assertEqual(row['poses'],self.data['gridPoses'])
            self.assertEqual(row['tubes'],row['poses']*18)
            self.assertCountEqual(row['counts'],('inside','outside','unresolved'))
            # A cell can have different classifications on different frames.
            self.assertLessEqual(row['eligible'],sum(row['counts'].values()))
            self.assertLessEqual(row['eligible'],self.data['summary']['candidates'])
            for k in ('inside','unresolved'):
                self.assertLessEqual(row[k],row['counts'][k])
                self.assertLessEqual(row[k],row['eligible'])
        counts = self.data['summary']
        self.assertGreaterEqual(sum(r['eligible'] for r in rows),counts['candidates'])
        self.assertGreaterEqual(sum(r['inside'] for r in rows),counts['inside'])
        self.assertGreaterEqual(counts['inside'],max(r['inside'] for r in rows))
        self.assertGreaterEqual(sum(r['unresolved'] for r in rows),counts['unresolved'])
        self.assertGreaterEqual(sum(r['counts']['outside'] for r in rows),counts['released'])
