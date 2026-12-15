"""Offline standing angle and matched geometry regressions."""
import subprocess
import unittest

from scripts import nine_chest_angles as study


class ChestAngles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_controls(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        self.assertTrue(d['controlsMatched'])
        self.assertEqual(d['anglesDeg'], study.ANGLES)
        self.assertEqual((d['drawings'], d['eligible'], d['offsetMm']), (64, 5428, 10))
        self.assertEqual(d['dips'], [5.25, 10.5])
        self.assertIsNone(d['fitVerified'])
        self.assertIsNone(d['loadedMotion'])
        old = study.read(study.dip.OUTPUT)['upright']
        self.assertEqual({k: d['original'][k] for k in old}, old)
        ref = study.read(study.arm.OUTPUT)['upright']['all']
        for grid, metrics in d['original']['mannequin'].items():
            for f in ('atColumns', 'clearAtColumns'):
                self.assertEqual(metrics['before'][f]['sides'], ref[grid][f]['sides'])

    def test_standing_angles(self):
        code = r"""
const assert=require('node:assert/strict'),m=require('./desk/rig-model'),curve=require('./desk/belt-curve');
const boxes=require('./scripts/nine_boxes'),{repose,angles}=require('./scripts/nine_chest_angles');
const p=require('./project/rig-profiles').profiles.find(v=>v.id==='middle');
assert.deepEqual(angles,{original:0,closer:-5,wider:5});
for(const n of [28,56]){
  const base=boxes.drawing(p,m.standing(),n,curve.reference(p,n),.5);
  const initial=JSON.stringify(base);
  for(const angle of Object.values(angles)){
    const {q,scene}=repose(base,p,n,angle);
    assert.equal(base.panels,scene.panels);
    assert.equal(base.zones,scene.zones);
    for(const side of ['left','right']){
      const [x,y,z]=q[side].upperArm;
      assert.equal(z,0);
      assert.equal(Math.sign(x),side==='left'?-1:1);
      assert.ok(Math.abs(Math.atan2(Math.abs(x),-y)-Math.atan(.26)-angle*Math.PI/180)<1e-10);
      assert.deepEqual(q[side].lowerArm,m.standing()[side].lowerArm);
    }
    for(const [i,b] of base.body.entries()){
      const a=scene.body[i];
      if(!angle||!/^.[ ](arm|forearm|hand|thumb)$/.test(b.name))assert.equal(a,b);
      else if(!b.name.endsWith(' arm')){
        for(const [k,v] of a.positions.entries()){
          const delta=a.positions[k%3]-b.positions[k%3];
          assert.ok(Math.abs(v-b.positions[k]-delta)<1e-9);
        }
      }
    }
  }
  assert.equal(JSON.stringify(base),initial);
}
"""
        subprocess.run(['node', '-e', code], cwd=study.ROOT, check=True, timeout=30)

    def test_paired_results(self):
        for angle in study.ANGLES:
            current = self.data[angle]
            self.assertEqual(current['n'], 64)
            for field in study.dip.METRICS:
                metrics = current[field]
                for grid in (*study.GRIDS, 'either', 'both'):
                    item = metrics[grid]
                    for c in [item, *item.get('byName', {}).values()]:
                        self.assertEqual(c['after']-c['before'], c['added']-c['removed'])
                    self.assertEqual(item['drawings'], {k: item[k] for k in item['drawings']})
                    if grid != 'both':
                        self.assertEqual(item['newPair'], item['added']+item['newOnFlagged'])
                for curve in study.CURVES:
                    self.assertEqual(metrics['either'][curve]+metrics['both'][curve],
                                     metrics['28'][curve]+metrics['56'][curve])
            for grid, fields in current['mannequin'].items():
                for curve, info in fields.items():
                    self.assertEqual(info['hits']['drawings'], current['chestArm'][grid][curve])
                    self.assertEqual(info['hits']['sides'], info['atColumns']['sides'] +
                                     info['clearAtColumns']['sides'])
                    self.assertLessEqual(info['atColumns']['sides'], info['hitAtBand']['sides'])
                    self.assertLessEqual(info['hitAtBand']['sides'], info['atBand']['sides'])
                    self.assertLessEqual(info['atBand']['sides'], info['anywhere']['sides'])
            for curve, changes in current.get('vsOriginal', {}).items():
                for field, counts in changes.items():
                    self.assertEqual(counts['before'], self.data['original'][field]['either'][curve])
                    self.assertEqual(counts['after'], current[field]['either'][curve])

    def test_closer_pose_counterexample(self):
        d = self.data['closer']
        for grid in (*study.GRIDS, 'either', 'both'):
            self.assertEqual([d['chestArm'][grid][c] for c in study.CURVES], [14, 1])
            self.assertEqual([d['combined'][grid][c] for c in study.CURVES], [21, 15])
        self.assertEqual(d['combined']['either']['newPair'], 0)
        self.assertEqual(d['vsOriginal']['after']['combined']['added'], 12)
        self.assertEqual(d['vsOriginal']['after']['combined']['newPair'], 13)
        local = d['mannequin']['either']
        self.assertEqual([local[c]['atColumns']['drawings'] for c in study.CURVES], [7, 0])
        for angle in study.ANGLES:
            for field in ('fold', 'degenerate', 'equipment'):
                self.assertFalse(any(self.data[angle][field]['either'][c] for c in study.CURVES))


if __name__ == '__main__':
    unittest.main()
