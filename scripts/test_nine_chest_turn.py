"""Offline tests of the upper chest contour on the recorded turn comparison."""
from itertools import product
import subprocess
import unittest

from scripts import nine_chest_turn_cases as cases


class Perturbation(unittest.TestCase):
    def test_fixed_lower_rows_and_side_taper(self):
        test = r"""
const assert=require('node:assert/strict');
const p=require('./project/rig-profiles').profiles[0];
const poses=require('./project/rig-poses').poses;
for(const q of [m.standing(),poses.find(v=>v.id==='right-turn')])for(const n of [28,56]){
  const g=m.shape(p,q);
  const original=boxes.drawing(p,q,n,curve.reference(p,n),.5);
  const base=chest.change(original,g,10.5).scene;
  const s=together.variants(base,g,belt.reference(p,n)).after;
  const src=rim.chest(s), saved=JSON.stringify(src);
  const zero=change(s,g,n,0),d=change(s,g,n,2.625);
  assert.equal(JSON.stringify(src),saved);
  assert.deepEqual(zero.next,src);
  assert.equal(zero.moved,0);
  assert.equal(zero.areaChange,0);
  assert.equal(zero.maxEdge,0);
  assert.deepEqual(src.indices,d.next.indices);
  assert.ok(d.minCos>0 && d.minCos<1 && d.maxEdge>0 && d.areaChange>0);
  assert.ok(d.joins<1e-8);
  const columns=rim.columns(s.panels,n);
  const locked=new Set(Object.values(s.chestMatches).flat());
  assert.equal(locked.size,20);
  const sides=[0,0];
  for(const [i,col] of columns.entries()){
    const degrees=180*col.angle/Math.PI;
    const away=Math.abs((degrees%180)-90);
    const u=Math.max(0,Math.min(1,(30-away)/15));
    const drop=2.625*(3*u*u-2*u*u*u);
    if(drop>0)sides[Number(degrees>=180)]++;
    for(let r=0;r<4;r++){
      const ix=r*columns.length+i;
      const a=position(src,ix),b=position(d.next,ix);
      if(r<2 || !drop || locked.has(i))assert.deepEqual(a,b);
      else for(let j=0;j<3;j++)assert.ok(Math.abs(a[j]-b[j]-drop*g.spine.y[j])<1e-9);
    }
  }
  assert.ok(sides[0]>0 && sides[1]===sides[0]);
  assert.equal(d.moved,sides[0]+sides[1]);
  assert.throws(()=>change(s,g,n===28?56:28,2.625));
}
"""
        self.assertEqual(cases.SHIFT, 2.625)
        result = subprocess.run(['node','-e',cases.WORKER+test], cwd=cases.ROOT,
                                text=True, input='{"tasks":[]}', capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_reject_new_crossings_even_when_the_count_is_unchanged(self):
        def status(labels=()):
            return dict(labels=list(labels), gear=[])
        label = 'Chest / R arm'
        control = {g:[[{},dict(labels=[label,'Waist / L forearm'], hits=[]),{}]]
                   for g in ('28','56')}
        data = {g:[[status([label]), status()]] for g in control}
        self.assertTrue(cases.verify(data, control))
        data['56'][0][1]['labels'] = ['Chest / L arm']
        self.assertFalse(cases.verify(data, control))
        data['56'][0][1]['labels'] = []
        data['56'][0][1]['gear'] = ['Box 1 / harness / Chest']
        self.assertFalse(cases.verify(data, control))
        data['56'][0][1]['gear'] = []
        data['56'][0][0]['labels'] = []
        with self.assertRaises(ValueError):
            cases.verify(data, control)

    def test_pilot_samples_each_affected_drawing_once(self):
        def panel():
            return dict(labels=['Waist / L forearm'])
        raw = [{g:[[panel() for _ in range(3)] for _ in range(2)] for g in ('28','56')}
               for _ in range(128)]
        raw[3]['28'][0][1]['labels'].append('Chest / L arm')
        raw[78]['56'][0][1]['labels'].append('Chest / R arm')
        for g in ('28', '56'):
            raw[122][g][1][1]['labels'].append('Chest / R arm')
            raw[88][g][0][0]['labels'].append('Chest / R arm')
        self.assertEqual(cases.pilots(raw), [0,3,64,78,122])
        raw[3]['28'][0][1]['labels'].pop()
        with self.assertRaises(ValueError):
            cases.pilots(raw)


GROUPS = ('old','right','all')
SAMPLES = ('original','next','pooled')
VARIANTS = ('before','after')


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts import nine_chest_turn as study
        cls.study = study
        cls.data = study.read(study.OUTPUT)
        cls.arms = study.read('project/nine-turn-arm.json')
        cls.pair = {(r['group'],r['sample']):r for r in study.read('project/nine-turn-pair.json')['rows']
                    if r['variant'] == 'right'}
        cls.joint = {(r['group'],r['cohort']):r for r in study.read('project/nine-turn-joint.json')['rows']
                     if r['variant'] == 'right'}

    def test_scope_and_coverage(self):
        d = self.data
        self.assertEqual(d['sources'], self.study.sources())
        self.assertEqual((d['drawings'],d['shift']), (128,2.625))
        self.assertRegex(d['rawHash'], r'^[0-9a-f]{64}$')
        self.assertEqual((d['pilot'], d['poses']), (5, 51))
        self.assertTrue(d['pilot'] <= d['tested'] <= d['drawings'])
        self.assertTrue(0 < d['minCos'] <= 1)
        self.assertGreater(d['maxEdge'], 0)
        self.assertGreaterEqual(d['maxAreaChange'], 0)
        self.assertTrue(0 <= d['joins'] <= 1e-8)
        for k in ('physicalFit','loadedMotion','materialResponse'):
            self.assertIsNone(d[k])
        if d['complete']:
            self.assertIsNone(d['stop'])
            self.assertEqual(d['tested'], 128)
            self.assertCountEqual([(r['group'],r['sample'],r['variant']) for r in d['rows']],
                                  product(GROUPS, SAMPLES, VARIANTS))
        else:
            self.assertIsNone(d['rows'])
            self.assertIn(d['stop'], ('new conflict', 'no pilot gain'))

    def test_previous_chest_events_before_the_change(self):
        # The complete original affected set is included in the pilot.
        # These controls hold even if a new conflict stops the comparison.
        d = self.data
        self.assertEqual(d['harness']['before'], self.arms['all']['options']['Chest']['any']['events'])
        self.assertEqual(d['gear']['before'], 0)
        for group in GROUPS:
            meshes = self.arms[group]['options']['Chest']['meshEvents']
            for mesh in ('28','56'):
                self.assertEqual(d['byMesh'][group][mesh]['before'], meshes[mesh])
        for mesh in ('28','56'):
            for key in ('before','after','removed','added'):
                self.assertEqual(d['byMesh']['all'][mesh][key],
                                 sum(d['byMesh'][g][mesh][key] for g in ('old','right')))
        reports = [d['gear'], d['harness']] + [r for g in d['byMesh'].values() for r in g.values()]
        for report in reports:
            self.assertEqual(report['before']+report['added']-report['removed'], report['after'])
            if d['complete']:
                self.assertEqual(report['added'], 0)

    def rows(self):
        if not self.data['complete']:
            self.skipTest('Incomplete probe has no population comparison')
        return {(r['group'],r['sample'],r['variant']):r for r in self.data['rows']}

    def test_original_hip_and_standing_controls(self):
        rows = self.rows()
        for g, sample in product(GROUPS, SAMPLES):
            baseline = rows[g,sample,'before']
            for key in ('gear', 'harness', 'geometryClear'):
                self.assertEqual(baseline[key], self.pair[g,sample][key])
            if sample == 'pooled':
                self.assertEqual(baseline['allClear'], self.arms[g]['before'])
            else:
                self.assertEqual(baseline['allClear'], self.joint[g,sample]['cases']['both']['allClear'])
            self.assertEqual((baseline['gained'], baseline['lost']), (0, 0))

    def test_local_change_respects_arm_ceiling(self):
        rows = self.rows()
        for group in GROUPS:
            limit = self.arms[group]['options']['Chest']['outer30']
            for sample,field in zip(SAMPLES, ('originalGain','nextGain','gain'), strict=True):
                before, after = (rows[group,sample,v] for v in VARIANTS)
                self.assertTrue(0 <= after['gained'] <= limit[field])
                self.assertEqual(after['allClear'], before['allClear']+after['gained']-after['lost'])
                self.assertEqual(after['lost'], 0)
                self.assertEqual(after['gear'], 0)
                self.assertLessEqual(after['allClear'], after['geometryClear'])
                self.assertLessEqual(after['gained'], before['harness']-after['harness'])
                self.assertEqual(after['geometryClear']+after['harness'], 128 if sample=='pooled' else 64)
            self.assertLessEqual(rows[group,'pooled','after']['allClear'], limit['after'])

    def test_pool_adds_drawings_but_poses_overlap(self):
        rows = self.rows()
        for group, variant in product(GROUPS, VARIANTS):
            a, b, both = (rows[group,s,variant] for s in SAMPLES)
            for key in ('gear','harness','geometryClear','allClear','gained','lost'):
                self.assertEqual(a[key]+b[key], both[key])
        for sample, variant in product(SAMPLES, VARIANTS):
            a, b, both = (rows[g,sample,variant] for g in GROUPS)
            n = 128 if sample=='pooled' else 64
            for key in ('geometryClear','allClear'):
                self.assertTrue(max(0,a[key]+b[key]-n) <= both[key] <= min(a[key], b[key]))


if __name__ == '__main__':
    unittest.main()
