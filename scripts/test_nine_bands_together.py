"""Offline paired controls for the two simultaneous virtual band changes."""
import subprocess
import unittest

from scripts import nine_bands_together as study


class Composition(unittest.TestCase):
    def test_changes_commute(self):
        code = r"""
const assert=require('node:assert/strict'), {variants}=require('./scripts/nine_bands_together');
const thigh=require('./scripts/nine_thigh_edge'), belt=require('./scripts/nine_waist_arm');
const chest=require('./scripts/nine_chest_dip'), boxes=require('./scripts/nine_boxes');
const {reference}=require('./desk/belt-curve'), m=require('./desk/rig-model');
const {waist,check}=require('./desk/waist-rims'), rim=require('./desk/chest-rim');
const p=require('./project/rig-profiles').profiles[0];
const q=require('./project/rig-poses').poses.find(v=>v.id==='right-step');
const g=m.shape(p,q);
for(const n of [28,56]){
  const scene=chest.change(boxes.drawing(p,q,n,reference(p,n),.5),g,10.5).scene;
  const old=JSON.stringify(scene);
  const {before,after,waist:waistOnly}=variants(scene,g,belt.reference(p,n));
  assert.equal(JSON.stringify(scene),old);
  assert.deepEqual(after,thigh.dip(waistOnly,g).changed);
  assert.deepEqual(waist(before),waist(scene));
  assert.notDeepEqual(waist(after),waist(scene));
  assert.deepEqual(after.panels,scene.panels);
  assert.deepEqual(after.body,scene.body);
  assert.equal(scene.matches.flat().length,30);
  assert.ok(check(after)<1e-7 && rim.check(after)<1e-7);
}
"""
        subprocess.run(['node','-e',code], cwd=study.ROOT, check=True, timeout=30)

    def test_distinct_drawings_and_grid_masks(self):
        def case(harness=(), gear=(), overlap=False):
            def data(h,g):
                return dict(harness=h,equipment=g,fold=[],degenerate=[])
            return dict(thighs=overlap,before=data(['old'],[]),waist=data([],[]),after=data(harness,gear))
        row = {'28':[case(['new']),case()], '56':[case(['new']),case(gear=['box'],overlap=True)]}
        self.assertEqual(study.masks([row],[0,1]), [dict(gear=True,harness=True,thighOverlap=True)])
        self.assertEqual(study.masks([row],[1]), [dict(gear=True,harness=False,thighOverlap=True)])
        group, _ = study.section([row], [0,1], True)
        self.assertEqual(group['n'], 1)
        self.assertEqual(group['combined']['either']['newOnFlagged'], 1)
        self.assertEqual(group['vsWaist']['either']['added'], 1)
        self.assertEqual(group['equipment']['either']['after'], 0)


class Together(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.thigh = study.read(study.thigh.OUTPUT)
        cls.waist = study.read(study.waist.OUTPUT)

    def test_sources(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        self.assertTrue(d['controlsMatched'])
        self.assertEqual((d['eligible'],d['seed'],d['drawings']), (5428,study.pilot.SEED,64))
        self.assertEqual((d['offsetMm'],d['lowerDrop'],d['chestDip'],d['closerDeg']), (10,.5,10.5,-5))
        self.assertLess(d['maxJoinError'], 1e-7)
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])

    def test_both_archives(self):
        def matched(row, old):
            for g in ('28','56','either','both'):
                a,b = row[g],old[g]
                self.assertEqual(a['before'], b['after'])
                self.assertEqual(a['drawings']['before'], b['drawings']['after'])
                if g!='both':
                    self.assertEqual({k:v['before'] for k,v in a['byName'].items() if v['before']},
                                     {k:v['after'] for k,v in b['byName'].items() if v['after']})
        for key in study.GROUPS:
            d = self.data[key]
            matched(d['all']['vsWaist'], self.waist[key]['combined'])
            self.assertEqual(d['all']['n']-sum(d['all']['overlap'].values()), d['apart']['n'])
            if key!='closer':
                for group in ('all','apart'):
                    old = self.thigh[key][group]
                    matched(d[group]['combined'],old['expanded'])
                    self.assertEqual(d[group]['n'], old['n'])

    def test_scene_accounting(self):
        for group in ('all','apart'):
            for metric in ('combined','vsWaist'):
                for g in ('28','56','either','both'):
                    total = self.data['all'][group][metric][g]
                    parts = [self.data[key][group][metric][g] for key in ('upright','step','turn')]
                    for key in ('before','after','added','removed'):
                        self.assertEqual(total[key], sum(p[key] for p in parts))
                    for name in study.GROUPS:
                        summary = self.data[name][group]
                        row = summary[metric][g]
                        self.assertEqual(row['after'], summary['combined'][g]['after'])
                        self.assertEqual(row['drawings']['after'], summary['combined'][g]['drawings']['after'])
                        for v in [row,row['drawings'],*row.get('byName',{}).values()]:
                            self.assertEqual(v['before']-v['removed'],v['after']-v['added'])
                        if g!='both':
                            self.assertEqual(row['newPair'], row['added']+row['newOnFlagged'])

    def test_residuals_and_guard(self):
        self.assertEqual(self.data['all']['all']['overlap'],dict(both=172,disagree=12))
        for phase,subset,total,initial,final,start,end in (
                ('all','all',1728,33,25,15,9), ('all','apart',1544,20,12,10,4),
                ('closer','all',64,14,11,14,11), ('closer','apart',57,13,10,13,10)):
            d = self.data[phase][subset]
            row = d['combined']['either']
            self.assertEqual((d['n'],row['before'],row['after']), (total,initial,final))
            self.assertEqual(row['drawings'],dict(before=start,after=end,removed=start-end,added=0))
            for metric in ('vsWaist','combined'):
                for mesh in ('28','56','either'):
                    self.assertEqual(d[metric][mesh]['newPair'],0)
            for metric in ('equipment','fold','degenerate'):
                self.assertEqual(d[metric]['either']['after'],0)
        self.assertEqual([self.data[k]['all']['combined']['either']['after']
                          for k in ('upright','step','turn')], [2,0,23])


if __name__=='__main__':
    unittest.main()
