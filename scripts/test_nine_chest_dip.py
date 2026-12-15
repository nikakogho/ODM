"""Offline comparison of the side dip against the frozen lower-band controls."""
import subprocess
import unittest

from scripts import nine_chest_dip as study


PHASES = ('upright', 'step', 'turn')
GRIDS = ('28', '56', 'either', 'both')
COUNTS = ('before', 'after', 'added', 'removed')


class DipGeometry(unittest.TestCase):
    def test_pair_changes_on_flagged_scene(self):
        def row(a=(), b=()):
            def hits(names):
                return dict(harness=names, equipment=[], fold=[], degenerate=[])
            return dict(before=hits(a), after=hits(b))

        # Both meshes flag the first scene for different arms. A new pair
        # replaces one of those hits and the other survives in a second pose.
        left, right = ['Chest / L arm'], ['Chest / R arm']
        data = {'28': [row(left, ['Chest / Trunk']), row()],
                '56': [row(right), row(b=right)]}
        result = study.compare([data], range(2))
        self.assertEqual(result['chestArm']['both']['before'], 1)
        union = result['combined']['either']
        self.assertEqual((union['before'], union['after'], union['newPair'], union['newOnFlagged']),
                         (1, 2, 2, 1))
        self.assertEqual(union['drawings'], dict(before=1, after=1, added=0, removed=0))
        self.assertEqual(union['byName'][right[0]], dict(before=1, after=1, added=1, removed=1))

    def test_single_public_profile(self):
        code = r"""
const assert = require('node:assert/strict'), m = require('./desk/rig-model');
const boxes = require('./scripts/nine_boxes'), {change} = require('./scripts/nine_chest_dip');
const {vertex} = require('./desk/waist-rims'), rim = require('./desk/chest-rim');
const {reference} = require('./desk/belt-curve');
const p = require('./project/rig-profiles').profiles.find(v=>v.id==='middle');
const q = require('./project/rig-poses').poses.find(v=>v.id==='right-step');
const g = m.shape(p,q);
for (const n of [28,56]) {
  const base=boxes.drawing(p,q,n,reference(p,n),.5), initial=JSON.stringify(base);
  const old=rim.chest(base);
  assert.deepEqual(rim.chest(change(base,g,5.25).scene),old);
  const next=change(base,g,10.5).scene, band=rim.chest(next);
  assert.equal(JSON.stringify(base),initial);
  assert.deepEqual(next,{...base,zones:base.zones.map(v=>v===old?band:v)});
  assert.deepEqual(band.indices,old.indices);
  const columns=rim.columns(base.panels,n);
  assert.equal(columns.length*12,band.positions.length);
  assert.equal(columns.filter(c=>c.name).length,20);
  for (const [i,{angle,name}] of columns.entries()) {
    const t=Math.max(0,Math.min(1,5*Math.abs(Math.sin(angle))-4));
    for (let row=0;row<4;row++) {
      const j=i+row*columns.length, a=vertex(old,j), b=vertex(band,j);
      if(name || !t)assert.deepEqual(a,b);
      assert.ok(Math.abs(m.dot(m.sub(a,b),g.spine.y)-5.25*t*t*(3-2*t))<1e-9);
    }
  }
  for (const panel of next.panels.filter(v=>v.family==='upper')) {
    for (const [k,id] of next.chestMatches[panel.name].entries())
      assert.deepEqual(vertex(panel,40+k),vertex(band,id));
  }
}
"""
        subprocess.run(['node', '-e', code], cwd=study.ROOT, check=True, timeout=30)


class ChestDip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.control = study.read('project/nine-depth-lower.json')
        cls.band = study.read('project/band-turn.json')
        cls.arm = study.read('project/nine-chest-arm.json')

    def test_sources_and_setting(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        self.assertTrue(d['controlsMatched'])
        for key in ('eligible', 'drawings', 'seed'):
            self.assertEqual(d[key], self.control[key])
        self.assertEqual((d['eligible'], d['drawings'], d['offsetMm']), (5428, 64, 10))
        self.assertLess(d['maxControlError'], 1e-7)
        self.assertLess(d['maxJoinError'], 1e-7)
        self.assertEqual(d['dips'], [5.25, 10.5])
        self.assertAlmostEqual(d['maxShift'], 5.25)
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])

    def test_baseline(self):
        for key in (*PHASES, 'all'):
            phase = {'upright': 'standing', 'all': 'sequence'}.get(key, key)
            old, cur = self.control[key]['all'], self.data[key]
            for field in ('n', 'drawings'):
                self.assertEqual(cur[field], old[field])
            for kind in ('harness', 'equipment', 'combined'):
                for grid in ('either', 'both'):
                    a, b = old[kind][grid], cur[kind][grid]
                    self.assertEqual(a['lower'], b['before'])
                    self.assertEqual(a['drawings']['lower'], b['drawings']['before'])
            for grid in ('28', '56'):
                names = self.band[phase]['all'][grid]['byName']
                self.assertEqual({k: v['lower'] for k, v in names.items() if v['lower']},
                                 {k: v['before'] for k, v in cur['harness'][grid]['byName'].items()
                                  if v['before']})
            # A bilateral hit counts once per scene. Agreement on the same
            # arm in #501 differs in principle from any hit on both meshes.
            for grid in ('28', '56', 'either'):
                arm = self.arm[key]['all'][grid]
                counts = cur['chestArm'][grid]
                self.assertEqual(counts['before'], arm['scenes'])
                self.assertEqual(counts['drawings']['before'], arm['drawings'])
                self.assertEqual(sum(v['before'] for v in counts['byName'].values()), arm['sides'])

    def test_residual_crossings(self):
        all_rows = self.data['all']
        self.assertEqual(all_rows['n'], 64*27)
        for kind in ('equipment', 'fold', 'degenerate', 'chestArm'):
            self.assertEqual(all_rows[kind]['either']['after'], 0)
        self.assertEqual(all_rows['chestArm']['either']['removed'], 34)
        self.assertEqual([self.data[k]['combined']['either']['after'] for k in PHASES], [3,0,52])
        any_mesh = all_rows['combined']['either']
        self.assertEqual((any_mesh['before'], any_mesh['after'], any_mesh['removed']), (88,55,33))
        self.assertEqual(any_mesh['drawings'], dict(before=27, after=21, removed=6, added=0))
        for grid in ('28', '56', 'either'):
            combined = all_rows['combined'][grid]
            self.assertEqual(combined['newPair'], 0)
            for name, pair in combined['byName'].items():
                if name not in ('Chest / L arm', 'Chest / R arm'):
                    self.assertEqual(pair['removed'], 0)

    def test_pairs_and_meshes(self):
        for kind in ('combined', 'harness', 'equipment', 'chestArm', 'fold', 'degenerate'):
            totals = self.data['all'][kind]
            phases = [self.data[p][kind] for p in PHASES]
            for grid in GRIDS:
                for key in COUNTS:
                    self.assertEqual(totals[grid][key], sum(p[grid][key] for p in phases))
            for metrics in [*phases, totals]:
                for state in ('before', 'after'):
                    self.assertEqual(metrics['either'][state] + metrics['both'][state],
                                     metrics['28'][state] + metrics['56'][state])
                for grid in GRIDS:
                    item = metrics[grid]
                    for c in (item, item['drawings'], *item.get('byName', {}).values()):
                        self.assertEqual(c['before'] - c['removed'], c['after'] - c['added'])
                        self.assertGreaterEqual(c['before'], c['removed'])
                    if grid != 'both':
                        self.assertEqual(item['newPair'], item['newOnFlagged'] + item['added'])
                        self.assertGreaterEqual(item['lostPair'], item['removed'])


if __name__ == '__main__':
    unittest.main()
