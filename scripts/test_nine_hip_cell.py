"""Offline controls for the right hip perturbation and the unmodified panel."""
from itertools import product
import subprocess
import unittest

from scripts import nine_hip_cell as study, nine_hip_cell_cases as cases


PROBES = (0, 22, 26)
HOLDOUT = tuple(n for n in range(27) if n not in PROBES)
GRIDS = (28, 56, 112, 224)


class SyntheticPanel(unittest.TestCase):
    def test_vertices_and_joins(self):
        # Run the same JS with an empty batch and a synthetic rectangle.
        # The displacement is normal to this panel, so either sign must
        # produce the same length, area and normal-angle statistics.
        checks = r"""
const assert=require('node:assert/strict');
const surface=m.surface('R hip','panel','',Array.from({length:9},(_,i)=>
  Array.from({length:5},(_,j)=>[0,i,j])));
const original=JSON.parse(JSON.stringify(surface));
const plus=compare(surface,.25),minus=compare(surface,-.25),zero=compare(surface,0);
assert.deepEqual(zero.next,original);
assert.equal(zero.minCos,1);
assert.equal(zero.maxEdge,0);
assert.equal(zero.areaChange,0);
for(const [row,sign] of [[plus,1],[minus,-1]]){
  assert.deepEqual(row.next.indices,original.indices);
  assert.notEqual(row.next.positions,surface.positions);
  for(let i=0;i<9;i++)for(let j=0;j<5;j++){
    const delta=sign*[0,0,0,.0625,.1875,.25,.125,0,0][i]*[0,0,0,.5,1][j];
    const k=3*(i*5+j);
    assert.deepEqual(row.next.positions.slice(k,k+3),[delta||0,i,j]);
  }
  assert.ok(row.minCos>0 && row.minCos<1);
  assert.ok(row.areaChange>0);
  // The largest stretch is the diagonal from (5,4) to (6,3).
  const diagonal=Math.hypot(1,1,.25-.0625)/Math.SQRT2;
  assert.ok(Math.abs(row.maxEdge-(diagonal-1))<1e-12);
}
for (const key of ['minCos','maxEdge','areaChange'])assert.equal(plus[key],minus[key]);
assert.deepEqual(surface,original);
assert.throws(()=>compare({...surface,indices:surface.indices.slice(3)},.5));
"""
        result = subprocess.run(['node', '-e', cases.WORKER+checks], cwd=cases.ROOT,
                                text=True, input='{"tasks":[]}', capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_panel_sources_share_thigh_but_not_other_conflicts(self):
        def observation():
            return dict(minCos=1, maxEdge=0, areaChange=0, conflicts=[], thigh=[0]*4)
        raw = [{s:[[observation(), observation()]] for s in ('28', '56')} for _ in range(128)]
        for s in ('28', '56'):
            raw[0][s][0][0]['thigh'][1] = 2
            raw[0][s][0][0]['conflicts'] = ['harness']
        raw[0]['28'][0][1]['conflicts'] = ['harness']
        raw[64]['56'][0][1]['thigh'][1] = 3
        raw[64]['28'][0][1]['conflicts'] = ['gear']
        _, changed = study.comparison(raw, [26], [0, .5])
        g, = [r for r in changed['grids'] if r['grid'] == 56]
        self.assertEqual(g, dict(grid=56, pose=26, before=1, after=1, added=1, removed=1,
                                 original=0, next=1))
        self.assertEqual(changed['conflicts'], dict(base=2, after=2, added=1, removed=1))
        raw[63]['56'][0][1]['thigh'].pop()
        with self.assertRaises(ValueError):
            study.comparison(raw, [26], [0, .5])


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.prior = study.read('project/nine-fit-misses.json')
        cls.panels = cls.report['rows'] + cls.report['remaining']
        cls.baselines = [r for r in cls.panels if r['shift'] == 0]

    def test_sources_and_scope(self):
        self.assertEqual(self.report['sources'], study.sources())
        self.assertEqual(self.report['drawings'], 128)
        self.assertEqual(self.report['poses'], list(PROBES))
        self.assertEqual(self.report['otherPoses'], list(HOLDOUT))
        for key in ('probeHash', 'remainingHash'):
            self.assertRegex(self.report[key], r'^[0-9a-f]{64}$')
        self.assertNotEqual(self.report['probeHash'], self.report['remainingHash'])
        for key in ('materialResponse', 'physicalFit', 'loadedMotion'):
            self.assertIsNone(self.report[key])
        for key, shifts, poses in [('rows', [0, -.25, .25, .5], PROBES), ('remaining', [0, .5], HOLDOUT)]:
            rows = self.report[key]
            self.assertCountEqual([r['shift'] for r in rows], shifts)
            for r in rows:
                self.assertCountEqual([(g['grid'], g['pose']) for g in r['grids']], product(GRIDS, poses))

    def test_unmodified_panel_matches_prior_probes(self):
        for base in self.baselines:
            self.assertAlmostEqual(base['minCos'], 1, places=12)
            self.assertEqual(base['maxEdge'], 0)
            self.assertEqual(base['maxAreaChange'], 0)
        old = {r['grid']:r for r in self.prior['hipProbe']}
        for g in [g for r in self.baselines for g in r['grids']]:
            self.assertEqual((g['before'], g['added'], g['removed']), (g['after'], 0, 0))
            if g['pose'] == 26:
                ref = old[g['grid']]
                self.assertEqual(g['after'], ref['drawings'])
                for key in ('original', 'next'):
                    self.assertEqual(g[key], ref[key])
            elif g['grid'] in (28, 56):
                self.assertEqual(g['after'], 0)

    def test_disjoint_drawings_and_delta_masks(self):
        baseline = {(g['grid'], g['pose']):g['after'] for r in self.baselines for g in r['grids']}
        self.assertEqual(len(baseline), 27*4)
        for row in self.panels:
            self.assertTrue(0 < row['minCos'] <= 1)
            self.assertGreaterEqual(row['maxAreaChange'], 0)
            if row['shift']:
                self.assertGreater(row['maxEdge'], 0)
            for g in row['grids']:
                self.assertEqual(g['before'], baseline[g['grid'], g['pose']])
                self.assertTrue(0 <= g['original'] <= 64 and 0 <= g['next'] <= 64)
                self.assertEqual(g['after'], g['original']+g['next'])
                self.assertTrue(0 <= g['removed'] <= g['before'])
                self.assertTrue(0 <= g['added'] <= 128-g['before'])
                self.assertEqual(g['after'], g['before']+g['added']-g['removed'])

    def test_other_conflicts_are_counted_separately(self):
        for row in self.panels:
            counts = row['conflicts']
            base, = [b for b in self.baselines if len(b['grids']) == len(row['grids'])]
            self.assertEqual(counts['base'], base['conflicts']['after'])
            self.assertTrue(0 <= counts['removed'] <= counts['base'])
            self.assertTrue(0 <= counts['added'] <= counts['after'])
            self.assertEqual(counts['after'], counts['base']+counts['added']-counts['removed'])
            if row['shift'] == 0:
                self.assertEqual((counts['added'], counts['removed']), (0, 0))

    def test_harness_union_retains_unrelated_misses(self):
        prior = self.prior['pooled']['either']
        sole = prior['pairs']['R hip / R thigh']['only']
        floor = prior['drawings'] - sole
        basic, extended = self.report['harnessMisses']
        self.assertEqual(basic['grids'], [28, 56])
        self.assertEqual(extended['grids'], list(GRIDS))
        self.assertEqual(basic['before'], prior['drawings'])
        self.assertEqual(extended['before'], basic['before'] + 1)
        for row in self.panels:
            if row['shift'] in (0, .5):
                self.assertEqual(row['conflicts']['after'], 0)
            if row['shift'] == .5:
                for g in row['grids']:
                    self.assertEqual(g['after'], int(g['pose'] == 26))
                    self.assertEqual(g['added'], 0)
        for entry in (basic, extended):
            self.assertEqual(entry['after'], entry['before']-entry['recovered']+entry['added'])
            self.assertEqual(entry['after'], entry['original']+entry['next'])
            self.assertEqual((entry['after'], entry['added']), (floor, 0))
            for key in ('original', 'next'):
                ref = self.prior[key]['either']
                self.assertEqual(entry[key], ref['drawings']-ref['pairs']['R hip / R thigh']['only'])


if __name__ == '__main__':
    unittest.main()
