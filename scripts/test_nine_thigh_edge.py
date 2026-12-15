"""Offline controls for the inner thigh edge, preserved failures and movement masks."""
import subprocess
import unittest

from scripts import nine_thigh_edge as study


class EdgeGeometry(unittest.TestCase):
    def test_hidden_pair_and_disagreement(self):
        def row(overlap=False):
            def reading(extra):
                return dict(harness=['existing'], equipment=[], fold=[], degenerate=[], extra=extra)
            return dict(thighs=overlap, hits=[], before=reading([]), after=reading(['new']))
        data = [{'28': [row(), row()], '56': [row(), row(True)]}]
        full = study.section(data, [0,1], False)
        apart = study.section(data, [0,1], True)
        for counts, n in [(full, 2),(apart, 1)]:
            self.assertEqual(counts['n'], n)
            self.assertEqual(counts['combined']['either']['newPair'], 0)
            self.assertEqual(counts['extra']['both']['added'], n)
            self.assertEqual(counts['expanded']['either']['added'], 0)
            self.assertEqual(counts['expanded']['either']['newOnFlagged'], n)

    def test_symmetric_change_preserves_attachments_and_section(self):
        code = r"""
const assert=require('node:assert/strict'), m=require('./desk/rig-model');
const {dip}=require('./scripts/nine_thigh_edge'), chest=require('./scripts/nine_chest_dip');
const {drawing}=require('./scripts/nine_boxes'), {reference}=require('./desk/belt-curve');
const {vertex}=require('./desk/waist-rims');
const p=require('./project/rig-profiles').profiles[0];
const q=require('./project/rig-poses').poses.find(v=>v.id==='right-step');
const g=m.shape(p,q);
for(const n of [28,56]){
  const base=chest.change(drawing(p,q,n,reference(p,n),.5),g,10.5).scene;
  const old=JSON.stringify(base);
  const {changed,loss}=dip(base,g);
  assert.equal(JSON.stringify(base),old);
  assert.deepEqual({...changed,zones:base.zones},base);
  assert.ok(loss.length===2 && loss.every(v=>v>0&&v<10));
  for(const [k,b] of base.zones.entries()){
    const next=changed.zones[k];
    if(!b.name.endsWith('thigh band')){assert.deepEqual(b,next);continue;}
    assert.deepEqual(next.indices,b.indices);
    const {s,thigh:t}=g.sides.find(v=>v.side===b.name[0]);
    for(let i=0;i<n;i++){
      const inward=-s*Math.sin(2*Math.PI*i/n);
      const a=j=>vertex(b,i+j*n), c=j=>vertex(next,i+j*n);
      assert.deepEqual(a(0),c(0));
      assert.deepEqual(a(1),c(1));
      for(const j of [2,3]){
        const v=m.sub(a(j),c(j)), h=m.dot(v,t.y);
        assert.ok(m.len(m.cross(v,t.y))<1e-8);
        assert.ok(h>=-1e-8 && h<=6.5+1e-8);
        if(inward<.5)assert.deepEqual(a(j),c(j));
        if(inward>.8)assert.ok(Math.abs(h-6.5)<1e-8);
      }
      const mid=m.bandCenter(.5), y=v=>m.dot(m.sub(v,t.o),t.y);
      const point=at=>m.mix(at(1),at(2),(mid-y(at(1)))/(y(at(2))-y(at(1))));
      assert.ok(y(c(1))<mid&&mid<y(c(2)));
      assert.ok(m.len(m.sub(point(a),point(c)))<1e-8);
    }
  }
}
"""
        subprocess.run(['node', '-e', code], cwd=study.ROOT, check=True, timeout=30)


class ThighEdge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.old = study.read(study.prior.OUTPUT)

    def test_controls(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        self.assertTrue(d['controlsMatched'])
        self.assertEqual((d['eligible'], d['seed'], d['drawings']), (5428, self.old['seed'], 64))
        self.assertEqual((d['offsetMm'], d['chestDip'], d['lowerDrop']), (10, 10.5, .5))
        self.assertEqual(d['maxShift'], 6.5)
        self.assertLess(d['maxJoinError'], 1e-7)
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])
        for p in ('upright', 'step', 'turn', 'all'):
            group, old = d[p]['all'], self.old[p]
            for g in ('28','56','either','both'):
                actual, prior = group['combined'][g], old['combined'][g]
                self.assertEqual(prior['after'], actual['before'])
                self.assertEqual(prior['drawings']['after'], actual['drawings']['before'])
                if g != 'both':
                    self.assertEqual({k:v['after'] for k,v in prior['byName'].items() if v['after']},
                                     {k:v['before'] for k,v in actual['byName'].items() if v['before']})

    def test_trace_and_mask(self):
        for subset,n,counts in [('all',1728,(7,8)), ('apart',1544,(5,6))]:
            group = self.data['all'][subset]
            self.assertEqual(group['n'], n)
            for grid,count in zip(('28','56'),counts):
                trace = group['trace'][grid]
                self.assertEqual((trace['upper'],trace['lower'],trace['count']), (count,0,count))
                self.assertGreater(trace['minInward'], .78)
                self.assertEqual(trace['middle'], 3 if subset == 'apart' else 4)
                self.assertIsNone(self.data['upright'][subset]['trace'][grid]['minInward'])

    def test_pairs(self):
        for subset in ('all', 'apart'):
            for metric in (*study.prior.METRICS, 'extra', 'expanded'):
                for g in ('28','56','either','both'):
                    total = self.data['all'][subset][metric][g]
                    parts = [self.data[p][subset][metric][g] for p in ('upright','step','turn')]
                    for k in ('before','after','added','removed'):
                        self.assertEqual(total[k], sum(part[k] for part in parts))
                    for item in [total,*parts]:
                        for v in (item,item['drawings'],*item.get('byName',{}).values()):
                            self.assertEqual(v['before']-v['removed'], v['after']-v['added'])
                        if g != 'both':
                            self.assertEqual(item['newPair'], item['added']+item['newOnFlagged'])

    def test_gains_with_and_without_thigh_overlap(self):
        for subset, start, end, drawings, pelvis in (
                ('all',55,33,(21,15),8), ('apart',24,20,(13,10),6)):
            group = self.data['all'][subset]
            self.assertEqual(group['expanded'], group['combined'])
            any_mesh = group['expanded']['either']
            self.assertEqual((any_mesh['before'], any_mesh['after']), (start,end))
            self.assertEqual((any_mesh['drawings']['before'],any_mesh['drawings']['after']), drawings)
            self.assertEqual(any_mesh['byName']['R thigh band / Pelvis'],
                             dict(before=pelvis, after=0, removed=pelvis, added=0))
            self.assertEqual(any_mesh['byName']['Waist / L forearm']['after'], 13)
            for grid in ('28','56','either'):
                self.assertEqual(group['expanded'][grid]['newPair'], 0)
            for metric in ('fold', 'degenerate', 'equipment', 'extra'):
                self.assertEqual(group[metric]['either']['after'], 0)
        lo, hi = self.data['bandAreaLossPercent']
        self.assertTrue(6.91 < lo < hi < 7)


if __name__ == '__main__':
    unittest.main()
