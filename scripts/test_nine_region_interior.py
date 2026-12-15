"""Offline checks of the direct interior review on the prior region sample."""
from hashlib import sha256
from itertools import product
import unittest

from scripts import nine_region_interior as study


GROUPS = {'controls':3,'all':128,'prior':108}
STATUS = {'surface','guardOnly','inside','confirmedInterior','unresolved','released','clear'}


class Decisions(unittest.TestCase):
    def test_sparse_indices(self):
        self.assertEqual(study.indices(0),[])
        for ids in ([0,47,48,49],[1151,1152,27647]):
            self.assertEqual(study.indices(sum(1<<i for i in ids)),ids)

    def test_priority(self):
        self.assertEqual(study.status(set()),{k:int(k=='clear') for k in STATUS})
        self.assertEqual(study.status({'surface'}),{k:int(k=='surface') for k in STATUS})
        for surface,inside,unresolved,confirmed in product((False,True),repeat=4):
            if confirmed and not inside:
                continue
            flags = {'guardOnly'}
            if surface:
                flags.add('surface')
            if inside:
                flags.add('inside')
            if unresolved:
                flags.add('unresolved')
            if confirmed:
                flags.add('confirmedInterior')
            if surface:
                active = {'surface'}
            elif inside:
                active = {'guardOnly','inside'}
                if confirmed:
                    active.add('confirmedInterior')
            elif unresolved:
                active = {'guardOnly','unresolved'}
            else:
                active = {'guardOnly','released','clear'}
            with self.subTest(flags=flags):
                self.assertEqual(study.status(flags),{k:int(k in active) for k in STATUS})


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.old = study.read('project/nine-region-transfer.json')

    def test_preserved_cohorts_and_releases(self):
        rows = self.report['rows']
        self.assertEqual([r['pose'] for r in rows],[*range(len(self.old['poses'])),'all'])
        for row,old in zip(rows,self.old['rows'],strict=True):
            self.assertEqual(row['pose'],old['pose'])
            for group,n in GROUPS.items():
                current,before = row[group],old[group]
                with self.subTest(pose=row['pose'],group=group):
                    self.assertEqual(set(current),STATUS | {'drawings'})
                    self.assertTrue(all(type(v) is int and 0<=v<=n for v in current.values()))
                    self.assertEqual(current['drawings'],n)
                    for key in ('drawings','surface','guardOnly'):
                        self.assertEqual(current[key],before[key])
                    self.assertLessEqual(current['confirmedInterior'],current['inside'])
                    self.assertEqual(current['guardOnly'],current['inside']+current['unresolved']+current['released'])
                    self.assertEqual(current['clear'],before['clear']+current['released'])
                    self.assertEqual(current['surface']+current['inside']+current['unresolved']+current['clear'],n)
            for key in STATUS:
                self.assertTrue(0<=row['all'][key]-row['prior'][key]<=20)
            self.assertEqual(row['controls']['clear'],3)

    def test_same_drawings_across_poses(self):
        rows = self.report['rows']
        for group,n in GROUPS.items():
            combined = rows[-1][group]
            single = [r[group] for r in rows[:-1]]
            self.assertLessEqual(combined['clear'],min(v['clear'] for v in single))
            self.assertGreaterEqual(combined['clear'],max(0,n-sum(n-v['clear'] for v in single)))
            self.assertGreaterEqual(combined['surface'],max(v['surface'] for v in single))
            # Interior evidence is per pose. Combining cannot manufacture
            # agreement between two meshes on separate poses or different cells.
            for k in ('inside','confirmedInterior','unresolved'):
                self.assertLessEqual(combined[k],sum(v[k] for v in single))

    def test_controls_against_full_recording(self):
        field = study.read('project/nine-direct-field.json')
        region = study.read('project/nine-region.json')
        self.assertEqual((region['neighbors'],region['unknown']),(6,True))
        self.assertEqual(len(region['cells']),self.old['cellsPerSide'])
        self.assertEqual(field['dims'],region['dims'])
        blocked = int(field['blockedHex'],16)
        nx,ny,nz = field['dims']
        for x,y,z in region['cells']:
            for i in (x,nx-1-x):
                self.assertTrue(0<i<nx-1 and 0<y<ny-1 and 0<z<nz-1)
                cell = i+nx*(y+ny*z)
                for offset in (0,-1,1,-nx,nx,-nx*ny,nx*ny):
                    self.assertFalse(blocked>>(cell+offset) & 1)
        for key in ('project/nine-region-transfer.json','scripts/nine_region_interior.py'):
            self.assertEqual(self.report['sources'][key],sha256((study.ROOT/key).read_bytes()).hexdigest())

    def test_only_guarded_frames_revisited(self):
        for key in ('poses','cellsPerSide','perSideL'):
            self.assertEqual(self.report[key],self.old[key])
        for key in ('physicalFit','loadedMotion','adjustmentVerified','actualPacking'):
            self.assertIsNone(self.report[key])
        # The prior group is a subset of all and the final row pools the poses.
        groups = [r[k] for r in self.report['rows'][:-1] for k in ('all','controls')]
        guards = sum(r['guardOnly'] for r in groups)
        jobs,tests = self.report['meshFrames'],self.report['cellTests']
        self.assertTrue(guards <= jobs <= 2*guards)
        self.assertTrue(jobs <= tests <= jobs*2*self.report['cellsPerSide'])
        queries = self.report['tubeQueries']
        self.assertEqual(set(queries),{'inside','outside','unresolved'})
        self.assertTrue(tests <= sum(queries.values()) <= 18*tests)
        self.assertGreaterEqual(queries['inside'],sum(r['inside']+r['confirmedInterior'] for r in groups))
        self.assertGreaterEqual(queries['unresolved'],sum(r['unresolved'] for r in groups))
        self.assertGreaterEqual(queries['outside'],sum(r['released'] for r in groups))
