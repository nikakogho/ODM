"""Offline checks for the frozen waist joins and paired arm guard."""
import subprocess
import unittest

from scripts import nine_waist_arm as study


class WaistArm(unittest.TestCase):
    def test_shared_boundaries_and_zero_control(self):
        code = r"""
const assert=require('node:assert/strict');
const m=require('./desk/rig-model'), rims=require('./desk/waist-rims'), curve=require('./desk/belt-curve');
const {profiles}=require('./project/rig-profiles'), boxes=require('./scripts/nine_boxes');
const {change,reference,locks}=require('./scripts/nine_waist_arm'), dip=require('./scripts/nine_chest_dip');
for(const n of [28,56]){
  const p=profiles.find(x=>x.id==='middle'),q=m.standing(),g=m.shape(p,q);
  const base=dip.change(boxes.drawing(p,q,n,curve.reference(p,n),.5),g,10.5).scene;
  const before=rims.waist(base),ref=reference(p,n), {n:width,matched}=locks(base);
  assert.deepEqual(change(base,g,ref,0).scene,base);
  const {scene,error}=change(base,g,ref,9), after=rims.waist(scene);
  assert.equal(error,0);
  assert.equal(scene.panels,base.panels);
  assert.equal(scene.body,base.body);
  assert.deepEqual(before.positions.slice(0,6*width),after.positions.slice(0,6*width));
  assert.ok(after.positions.some((v,i)=>Math.abs(v-before.positions[i])>1));
  for(const id of matched)assert.deepEqual(rims.vertex(before,id),rims.vertex(after,id));
  assert.equal(matched.size,30);
  const upper=[...matched].find(i=>i>=3*width);
  ref.weights[upper%width]=1;
  assert.throws(()=>change(base,g,ref,9),/Moved a join/);
}
"""
        subprocess.run(['node','-e',code],cwd=study.ROOT,check=True,timeout=45)

    def test_archived_counts(self):
        data = study.read(study.OUTPUT)
        self.assertEqual(data['sources'],study.sources())
        base, guard = study.read(study.dip.OUTPUT), study.read(study.angles.OUTPUT)
        self.assertEqual(data['maxJoinError'],0)
        self.assertIsNone(data['fitVerified'])
        self.assertIsNone(data['loadedMotion'])
        for k in (*study.dip.prior.fit.GROUPS,'closer'):
            old = guard[k] if k=='closer' else base[k]
            for metric in study.dip.METRICS:
                for grid, row in data[k][metric].items():
                    control = old[metric][grid]
                    self.assertEqual(row['before'],control['after'])
                    self.assertEqual(row['drawings']['before'],control['drawings']['after'])
                    if grid!='both':
                        def counts(items,which):
                            return {k:v[which] for k,v in items['byName'].items() if v[which]}
                        self.assertEqual(counts(row,'before'),counts(control,'after'))
                    for totals in (row,row['drawings']):
                        self.assertEqual(totals['before']+totals['added'],totals['after']+totals['removed'])
        self.assertEqual(data['all']['n'],1728)
        self.assertEqual(data['closer']['n'],64)

    def test_obstructions(self):
        data = study.read(study.OUTPUT)
        for k,expected in [('all',[15,13,13,0,0,15,15]),('closer',[12,12,12,1,1,12,12])]:
            order = ['any','locked','lockedTop','upperEnds','lower','middle','upper']
            values = data[k]['trace']
            self.assertEqual([values[key]['either']['scenes'] for key in order],expected)
            for g in (*study.GRIDS,'either'):
                r = data[k]['waistArm'][g]
                self.assertEqual(r['before'],values['any'][g]['scenes'])
                self.assertGreaterEqual(r['after'],values['upperEnds'][g]['scenes'])


if __name__ == '__main__':
    unittest.main()
