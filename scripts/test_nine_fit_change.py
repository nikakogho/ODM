"""Independent checks on the original cohort and two fixed chest contours."""
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / 'project' / f'nine-{name}.json').read_bytes())


class FitChange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = read('fit-change')
        cls.old = read('chest-turn')
        cls.arm = read('turn-arm')['all']['options']['Chest']
        cls.ledger = read('trim-stance')['rows'][-1]

    def test_development_inputs(self):
        self.assertEqual(self.ledger['case'], 'trimmed')
        self.assertEqual(self.ledger['all128']['pass60'], 120)
        self.assertEqual(read('region-trim')['rows']['all']['storage60'], 128)
        self.assertEqual(self.old['shift'], 2.625)
        self.assertEqual(self.arm['any']['drawings'], 3)
        self.assertEqual(self.arm['free'], self.arm['any'])
        self.assertTrue({'project/nine-region-trim.json', 'project/nine-trim-stance.json',
                         'project/nine-chest-turn.json', 'project/nine-turn-pair.json',
                         'scripts/nine_fit_change.py', 'scripts/nine_fit_change.js'}
                        <= self.result['sources'].keys())
        for path, digest in self.result['sources'].items():
            self.assertNotIn('holdout', path)
            self.assertNotIn('..', Path(path).parts)
            self.assertIn(Path(path).parts[0], ('scripts', 'project', 'desk'))
            self.assertEqual(sha256((ROOT / path).read_bytes()).hexdigest(), digest, path)

    def test_scope_and_shape(self):
        data = self.result
        self.assertEqual(set(data), {'sources', 'workerHash', 'pilot', 'tested', 'poses',
            'complete', 'stop', 'rows', 'minCos', 'maxEdge', 'verticalGapMm', 'maxAreaChange',
            'joins', 'scope', 'physicalFit', 'actualPacking', 'loadedMotion', 'materialResponse',
            'adjustmentVerified'})
        self.assertRegex(data['workerHash'], r'^[0-9a-f]{64}$')
        self.assertEqual(data['pilot'], self.old['pilot'])
        self.assertEqual(data['poses'], len(read('region-joint')['poses']))
        self.assertEqual(data['poses'], 60)
        self.assertTrue(5 <= data['tested'] <= 128)
        self.assertEqual([r['drop'] for r in data['rows']], [0, self.old['shift'], 3.9375])
        self.assertTrue(0 < data['minCos'] <= 1)
        self.assertTrue(0 <= data['joins'] <= 1e-8)
        for key in ('maxEdge', 'maxAreaChange'):
            self.assertTrue(math.isfinite(data[key]) and data[key] > 0)
        self.assertTrue(math.isfinite(data['verticalGapMm']))
        for key in ('physicalFit', 'actualPacking', 'loadedMotion', 'materialResponse',
                    'adjustmentVerified'):
            self.assertIsNone(data[key])
        if data['complete']:
            self.assertEqual(data['tested'], 128)
            self.assertIsNone(data['stop'])
            self.assertGreater(data['verticalGapMm'], 0)
        else:
            self.assertTrue(data['stop'])
            for row in data['rows']:
                for key in ('geometryClear', 'joint', 'gained', 'lost'):
                    self.assertIsNone(row[key])

    def test_event_union(self):
        original, earlier, candidate = self.result['rows']
        # The pilot contains every drawing with an earlier chest crossing.
        # Count each labelled pair once per drawing and pose across the meshes.
        for row in (original, earlier, candidate):
            self.assertEqual(set(row), {'drop', 'byMesh', 'events', 'added', 'removed', 'affected',
                                        'geometryClear', 'joint', 'gained', 'lost'})
            self.assertEqual(set(row['byMesh']), {'28', '56'})
            self.assertTrue(0 <= row['affected'] <= min(row['events'], self.result['tested']))
            for key in ('events', 'added', 'removed'):
                self.assertIs(type(row[key]), int)
                self.assertGreaterEqual(row[key], 0)
            self.assertEqual(row['events'], original['events'] - row['removed'] + row['added'])
            counts = []
            for grid, value in row['byMesh'].items():
                self.assertEqual(set(value), {'events', 'added', 'removed'})
                self.assertTrue(all(type(n) is int and n >= 0 for n in value.values()))
                n = original['byMesh'][grid]['events']
                self.assertEqual(value['events'], n + value['added'] - value['removed'])
                counts.append(value['events'])
                if self.result['complete']:
                    self.assertEqual(value['added'], 0)
            self.assertTrue(max(counts) <= row['events'] <= sum(counts))
        self.assertEqual(original['affected'], self.arm['any']['drawings'])
        if not self.result['complete']:
            return  # A new contact in the nine added poses can stop the comparison.
        for row, key in ((original, 'before'), (earlier, 'after')):
            self.assertEqual(row['events'], self.old['harness'][key])
            for grid, value in row['byMesh'].items():
                self.assertEqual(value['events'], self.old['byMesh']['all'][grid][key])
        self.assertEqual(earlier['affected'], self.old['harness']['newLabels']['Chest / R arm'])

    def test_paired_recovery(self):
        if not self.result['complete']:
            self.skipTest('Stopped comparison has no cohort counts')
        base = self.ledger['matched']
        # All three earlier chest-only failures clear the trimmed floor screen.
        # A change to those events alone cannot rescue the other drawings.
        for row in self.result['rows']:
            restored = self.arm['any']['drawings'] - row['affected']
            self.assertTrue(0 <= restored <= 3)
            self.assertEqual((row['gained'], row['lost']), (restored, 0))
            self.assertEqual(row['geometryClear'], base['drawings'] + restored)
            self.assertEqual(row['joint'], base['pass60'] + restored)
            self.assertEqual(row['geometryClear'] - row['joint'], self.ledger['missStanding'])
        self.assertEqual(self.result['rows'][1]['joint'], 110)

    @unittest.skipUnless(os.environ.get('ODM_CHECK_SURVEY') == '1',
                         'Optional check of the local development recordings')
    def test_local_masks(self):
        folder = ROOT / 'tmp' / 'fit663'
        if not folder.is_dir():
            self.skipTest('Local recordings unavailable')
        files = list(folder.glob('[0-9]*.json'))
        self.assertEqual(len(files), self.result['tested'])
        masks = [{g: set() for g in ('28', '56')} for _ in range(3)]
        min_gap = math.inf
        for path in files:
            row = json.loads(path.read_bytes())['row']
            min_gap = min(min_gap, row['verticalGapMm'])
            for grid in ('28', '56'):
                self.assertEqual(len(row[grid]), 60)
                for frame, entries in enumerate(row[grid]):
                    for mask, entry in zip(masks, entries, strict=True):
                        for key in ('labels', 'gear'):
                            mask[grid].update((path.stem, frame, label) for label in entry[key])
        self.assertEqual(min_gap, self.result['verticalGapMm'])
        base = set.union(*masks[0].values())
        if self.result['complete']:
            # Equal totals alone could conceal different affected drawings or poses.
            self.assertFalse(set.union(*masks[1].values()) ^ set.union(*masks[2].values()))
        for mask, row in zip(masks, self.result['rows'], strict=True):
            union = set.union(*mask.values())
            self.assertEqual(row['affected'], len({name for name, _, _ in union}))
            for g, hits in [*mask.items(), (None, union)]:
                before = masks[0][g] if g else base
                stats = row['byMesh'][g] if g else row
                for key, n in (('events', len(hits)), ('added', len(hits-before)),
                               ('removed', len(before-hits))):
                    self.assertEqual(stats[key], n)
