"""Offline checks of bilateral hip contours and the frozen turn comparison."""
import subprocess
from itertools import product
import unittest
from unittest.mock import patch

from scripts import nine_turn_pair as study, nine_turn_pair_cases as cases


class Inputs(unittest.TestCase):
    def test_mirror_is_in_panel_coordinates(self):
        # Use a symmetric standing drawing to check the perturbation, without
        # assuming that either recorded turn is the reflection of the other.
        check = r"""
const assert=require('node:assert/strict');
const profile=require('./project/rig-profiles').profiles[0];
for(const n of [28,56]){
  const p=boxes.drawing(profile,m.standing(),n,curve.reference(profile,n),.5);
  const l=find(p.panels,'L hip'),r=find(p.panels,'R hip');
  const before=JSON.stringify([l,r]);
  const L=compare(l,-.5).next,R=compare(r,.5).next;
  assert.equal(JSON.stringify([l,r]),before);
  assert.deepEqual(L.indices,l.indices);
  assert.deepEqual(R.indices,r.indices);
  const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-10);
  for(let i=0;i<=8;i++)for(let j=0;j<=4;j++){
    const a=position(L,5*i+4-j),b=position(R,5*i+j);
    const oldL=position(l,5*i+4-j),oldR=position(r,5*i+j);
    const delta=[0,0,0,.125,.375,.5,.25,0,0][i]*[0,0,0,.5,1][j];
    close(a[0],-b[0]);
    close(a[0],oldL[0]-delta);
    close(b[0],oldR[0]+delta);
    for(const k of [1,2]){
      close(a[k],b[k]);
      assert.equal(a[k],oldL[k]);
      assert.equal(b[k],oldR[k]);
    }
  }
}
"""
        result = subprocess.run(['node', '-e', cases.WORKER+check], cwd=cases.ROOT, text=True,
                                input='{"tasks":[]}', capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_recorded_turn_selection(self):
        counts = cases.read('project/rig-replay.json')['groupCounts']
        left = [dict(group='left-turn', scheduled=True, pose=i) for i in range(counts['left-turn'])]
        right = [dict(group='right-turn', scheduled=True, pose=100+i) for i in range(counts['right-turn'])]
        extra = [dict(group='left-turn', scheduled=False), dict(group='right-turn'),
                 dict(group='right-step', scheduled=True)]
        records = right[:5]+left+extra+right[5:]
        hand = cases.prior.step.dip.prior.band.prior.turn_check.hand
        with patch.object(hand, 'inputs', return_value=records):
            a, b = cases.scheduled()
            self.assertEqual((len(a), len(b)), (25, 24))
            self.assertEqual((a,b), (left,right))
            records.pop()
            with self.assertRaises(ValueError):
                cases.scheduled()


class FineMasks(unittest.TestCase):
    def test_all_four_fine_probes_and_coarse_hits(self):
        codes = ('L hip / L thigh', 'R hip / R thigh')
        for flags in product([False, True], repeat=6):
            # Preserve unrelated original conflicts. A gear hit is separate.
            labels = {'L hip / L hand', 'Waist / L thigh'}
            labels.update(c for c, hit in zip(codes, flags[:2]) if hit)
            entry = dict(labels=sorted(labels), hits=['Box 1 / harness / L hip'],
                         L=list(flags[2:4]), R=list(flags[4:]))
            for refine in (False, True):
                expected = labels.copy()
                if refine and any(flags[2:4]):
                    expected.add(codes[0])
                if any(flags[4:]):
                    expected.add(codes[1])
                self.assertEqual(study.select(entry, refine), expected)
                self.assertEqual(entry['labels'], sorted(labels))

    def test_malformed_probe_rejected(self):
        for side in ('L','R'):
            for invalid in ([False], [False, False, True], [1, False], [False, None]):
                entry = dict(labels=[], hits=[], L=[False, False], R=[False, False])
                entry[side] = invalid
                with self.subTest(side=side, invalid=invalid), self.assertRaises(ValueError):
                    study.select(entry, True)

    def test_second_turn_can_change_who_passes(self):
        def entry():
            return dict(labels=[], hits=[], L=[False, False], R=[False, False])

        raw = [{g:[[entry() for _ in range(3)] for _ in range(51)] for g in ('28','56')}
               for _ in range(3)]
        # Both meshes flag the same conflict. The second drawing loses
        # clearance only on a fine thigh, in the final recorded right turn.
        for g in ('28', '56'):
            raw[0][g][26][0]['labels'].append('R hip / R thigh')
            raw[0][g][26][0]['R'][1] = True
            raw[1][g][50][2]['L'][0] = True
            for v in (0, 2):
                raw[2][g][27][v]['labels'].append('L hip / L hand')
                raw[2][g][27][v]['hits'].append('Box 1 / harness / L hip')
        events = study.events(raw)
        self.assertEqual(events['old', 'baseline'][1], {(0, 26, 'R hip / R thigh')})
        self.assertEqual(study.ids(events['right', 'paired'][1]), {1, 2})
        row = study.count('original', 'all', 'paired', events)
        self.assertEqual((row['geometryClear'], row['before']), (62, 62))
        self.assertEqual((row['gained'], row['lost']), (1, 1))
        self.assertEqual((row['gearEvents'], row['harnessEvents']), (1, 2))
        self.assertEqual((row['newHarness'], row['lostHarness']), (1, 1))


SCOPES = ('control', 'old', 'right', 'all')
VARIANTS = ('baseline', 'right', 'paired')
SAMPLES = ('original', 'next', 'pooled')


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = {(r['group'], r['variant'], r['sample']):r for r in cls.data['rows']}

    def test_coverage(self):
        self.assertEqual(self.data['sources'], study.sources())
        self.assertRegex(self.data['rawHash'], r'^[0-9a-f]{64}$')
        self.assertEqual((self.data['leftCount'], self.data['rightCount'], self.data['drawings']),
                         (25, 24, 128))
        self.assertEqual(self.data['poses'], 51)
        self.assertEqual(sum(self.data['recordings']['left'].values()), 25)
        self.assertEqual(sum(self.data['recordings']['right'].values()), 24)
        for key in ('physicalFit','materialResponse','loadedMotion'):
            self.assertIsNone(self.data[key])
        self.assertTrue(0 < self.data['minCos'] <= 1)
        self.assertEqual(len(self.data['rows']), len(self.rows))
        self.assertCountEqual(self.rows.keys(), product(SCOPES, VARIANTS, SAMPLES))

    def test_original_27_poses_and_right_panel(self):
        previous = study.read('project/nine-hip-joint.json')
        hip = study.read('project/nine-hip-cell.json')
        archive = {(r['group'], r['variant']):r for r in previous['rows']}
        full = hip['harnessMisses'][1]
        self.assertEqual(full['grids'], [28, 56, 112, 224])
        for variant, label, field in [('baseline', 'refined', 'before'), ('right', 'bow', 'after')]:
            for sample in ('original', 'next'):
                row = self.rows['control',variant,sample]
                ref = archive[sample,label]
                for k in ('gear','harness','geometryClear'):
                    self.assertEqual(row[k], ref[k])
            row = self.rows['control',variant,'pooled']
            self.assertEqual(row['harness'], full[field])
        change = self.rows['control','right','pooled']
        self.assertEqual((change['gained'], change['lost']), (full['recovered'], full['added']))

    def test_drawing_masks_are_paired(self):
        for (scope, variant, sample), row in self.rows.items():
            n = 128 if sample == 'pooled' else 64
            count, gear, harness = row['geometryClear'], row['gear'], row['harness']
            self.assertTrue(0 <= min(gear, harness) <= max(gear, harness) <= n)
            self.assertTrue(max(0, n-gear-harness) <= count <= n-max(gear, harness))
            base = self.rows[scope, 'baseline', sample]['geometryClear']
            self.assertEqual(row['before'], base)
            self.assertTrue(0 <= row['gained'] <= n-base)
            self.assertTrue(0 <= row['lost'] <= base)
            self.assertEqual(count, base + row['gained'] - row['lost'])
            if variant == 'baseline':
                self.assertEqual((row['gained'], row['lost']), (0, 0))

    def test_pooled_counts_are_disjoint_by_drawing(self):
        for scope, variant in product(SCOPES, VARIANTS):
            first, second, pooled = (self.rows[scope,variant,s] for s in SAMPLES)
            for k in ('gear','harness','geometryClear','before','gained','lost',
                      'gearEvents','harnessEvents','newGear','lostGear','newHarness','lostHarness'):
                self.assertEqual(first[k]+second[k], pooled[k])
            for key in ('gear','harness'):
                labels = self.data['pairs'][scope][variant][key]
                self.assertTrue(pooled[key] <= sum(labels.values()) <= pooled[key+'Events'])
                self.assertTrue(all(0 < n <= pooled[key] for n in labels.values()))
                previous = self.rows[scope,'baseline','pooled'][key+'Events']
                self.assertEqual(pooled[key+'Events'], previous + pooled['new'+key.title()]
                                 - pooled['lost'+key.title()])

    def test_extra_mesh_and_right_turns(self):
        for variant, sample in product(VARIANTS, SAMPLES):
            control, old, right, total = (self.rows[s,variant,sample] for s in SCOPES)
            n = 128 if sample == 'pooled' else 64
            self.assertEqual(old['gear'], control['gear'])
            self.assertGreaterEqual(old['harness'], control['harness'])
            self.assertLessEqual(old['geometryClear'], control['geometryClear'])
            for k in ('gear', 'harness'):
                self.assertTrue(max(old[k],right[k]) <= total[k] <= min(n,old[k]+right[k]))
            a, b = old['geometryClear'], right['geometryClear']
            self.assertTrue(max(0, a+b-n) <= total['geometryClear'] <= min(a,b))
            for k in ('gained', 'lost'):
                self.assertLessEqual(total[k], old[k]+right[k])
            # Pose IDs are disjoint across the directions, even when the
            # same drawing fails both and therefore counts just once.
            for k in ('gearEvents','harnessEvents','newGear','lostGear','newHarness','lostHarness'):
                self.assertEqual(total[k], old[k] + right[k])


if __name__ == '__main__':
    unittest.main()
