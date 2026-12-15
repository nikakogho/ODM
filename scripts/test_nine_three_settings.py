"""Check the three-setting choices and public controls without drawing-level data."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import unittest

from scripts import nine_three_settings as study


ROOT = Path(__file__).resolve().parents[1]
SETTINGS = (155,160,175)


def read(label):
    return json.loads((ROOT/'project'/f'nine-{label}.json').read_bytes())


class Selection(unittest.TestCase):
    def test_observed_grid_with_every_eligibility_mask(self):
        reference = read('donning-range')
        self.assertEqual(reference['cover']['settings'],list(SETTINGS))
        planes = [v['planeMm'] for v in reference['fixed']]
        self.assertEqual(planes,list(range(135,200,5)))
        for n in range(4):
            for subset in combinations(SETTINGS,n):
                eligible = set(subset)
                for q in planes:
                    with self.subTest(q=q,eligible=subset):
                        nearest = 155 if q<=155 else 160 if q<=165 else 175
                        ceiling = 155 if q<=155 else 160 if q<=160 else 175
                        self.assertEqual(study.choose(q,'original',eligible),q)
                        self.assertEqual(study.choose(q,'nearest',eligible),nearest)
                        self.assertEqual(study.choose(q,'ceiling',eligible),ceiling)
                        # Start at the highest eligible position. Replace it
                        # only for a strictly smaller change from the reference.
                        expected = subset[-1] if subset else nearest
                        for p in reversed(subset):
                            if abs(q-p)<abs(q-expected):
                                expected = p
                        self.assertEqual(study.choose(q,'standing',eligible),expected)

    def test_rearward_tie_and_no_eligible_position(self):
        self.assertEqual(study.choose(165,'standing',{155,175}),175)
        self.assertEqual(study.choose(165,'standing',set()),160)
        self.assertEqual(study.choose(195,'ceiling',{155}),175)
        self.assertEqual(study.choose(195,'standing',{155}),155)

    def test_invalid_choices(self):
        for q in (-5,0,145.5,152,True):
            with self.assertRaises(ValueError):
                study.choose(q,'nearest',set())
        with self.assertRaises(ValueError):
            study.choose(155,'standing',{155,170})
        with self.assertRaises(ValueError):
            study.choose(155,'unknown',set())


class Scoring(unittest.TestCase):
    def test_mirrored_storage_and_pose_order(self):
        field = read('region-trim')
        nx,ny,nz = field['dims']
        self.assertEqual((nx,ny,nz),(48,24,24))
        cells = sorted((z*ny+y)*nx+side for x,y,z in field['cells']
                       for side in (x,nx-1-x))
        self.assertEqual(len(set(cells)),1450)
        turns = list(range(1,60))
        choices = [dict(original=165,nearest=160,ceiling=175,standing=160)]*4
        inputs = [(0,dict(tasks=list('abcd'),turns=turns))]
        (start,job), = study.jobs(inputs,choices)
        self.assertEqual(start,0)
        self.assertEqual(job['tests'],dict(cellIndices=cells,originMm=field['originMm'],
                                            stepMm=field['stepMm']))
        self.assertEqual(job['turns'],[None,*turns])
        self.assertEqual(job['tasks'],[dict(profile=p,settings=[160,165,175]) for p in 'abcd'])

    def test_contacts_at_either_mesh_and_last_pose(self):
        settings = [155,160,165,175]
        raw = {n:[[[False,second] for _ in settings] for _ in range(60)]
               for n,second in [('28',False),('56',None)]}
        raw['56'][0][0][0] = True
        raw['28'][59][1][1] = True
        raw['56'][59][3][0] = True
        self.assertEqual(study.decode(raw,settings),{
            155:(True,True,False),160:(False,False,True),
            165:(False,False,False),175:(False,True,False)})
        raw['28'][59][1][1] = None
        with self.assertRaises(ValueError):
            study.decode(raw,settings)
        raw['28'].pop()
        with self.assertRaises(ValueError):
            study.decode(raw,settings)

    def test_changed_setting_joint_accounting(self):
        # Drawing 1 gains floor clearance. Drawings 2 and 5 fail during
        # standing at 160. Only the moving checks reject 3 and 4 there.
        ids = set(range(8))
        gear = {p:ids for p in (*SETTINGS,165)}
        floor = dict(gear)
        floor[165] = ids-{1}
        gear[160] = ids-{2}
        floor[160] = ids-{5}
        choices = [dict(original=165,nearest=160,ceiling=175,
                        standing=175 if i in (2,5) else 160) for i in range(8)]
        hits = [{p:(i==2 and p==160,i in (2,3) and p==160,i==4 and p==160)
                 for p in set(c.values())} for i,c in enumerate(choices)]
        rows = study.summarize(ids-{6},ids-{7},gear,floor,choices,hits)
        keys = ('changed','staticClear','gearMiss','storageGearMiss','geometry60',
                'storage60','standing','joint60','retained','gained','lost')
        self.assertEqual({r['rule']:tuple(r[k] for k in keys) for r in rows},{
            'original':(0,7,0,0,7,7,7,5,5,0,0),
            'nearest': (8,6,2,1,5,6,7,2,1,1,4),
            'ceiling': (8,8,0,0,7,7,8,6,5,1,0),
            'standing':(8,8,1,1,6,6,8,4,3,1,2)})
        losses = ('priorStaticLoss','priorGearLoss','priorStorageLoss','priorFloorLoss')
        self.assertEqual({r['rule']:tuple(r[k] for k in losses) for r in rows},{
            'original':(0,0,0,0),'nearest':(2,2,1,1),
            'ceiling':(0,0,0,0),'standing':(0,1,1,0)})
        # Original storage hits invalidate the reuse of the fixed storage mask.
        for p,bad in [(165,(False,False,True)),(165,(False,True,False)),
                      (160,(True,True,False))]:
            corrupted = [dict(h) for h in hits]
            corrupted[0][p] = bad
            with self.assertRaises(ValueError):
                study.summarize(ids-{6},ids-{7},gear,floor,choices,corrupted)


class Published(unittest.TestCase):
    def test_original_storage_and_static_controls(self):
        complete = read('holdout-complete')
        earlier = read('holdout-joint')
        fixed = read('donning-range')
        self.assertEqual(earlier['selectionDigest'],complete['selectionDigest'])
        self.assertEqual(earlier['poses'],complete['poses'])
        self.assertEqual([v['pose'] for v in complete['rows']],[*range(60),'all'])
        self.assertEqual(complete['queries']['inside'],0)
        self.assertEqual(complete['queries']['unresolved'],0)
        self.assertEqual(complete['queries']['outside'],325944)
        for row in complete['rows']:
            for label in ('original','trimmed'):
                for kind in ('gear','inside','confirmedInterior','unresolved'):
                    self.assertEqual(row[label][kind],0)
        trimmed, = [v for v in earlier['rows'] if v['case']=='trimmed']
        self.assertEqual(trimmed['joint60'],fixed['cover']['clear'])
        self.assertEqual(trimmed['storage60'],complete['rows'][-1]['trimmed']['clear'])
        self.assertEqual((trimmed['joint60'],trimmed['storage60']),(99,121))

    def test_frozen_public_comparison(self):
        report = read('three-settings')
        earlier = read('holdout-joint')
        self.assertEqual(report['sources'],study.sources())
        for key,digest in report['sources'].items():
            self.assertEqual(sha256((ROOT/key).read_bytes()).hexdigest(),digest,key)
        self.assertEqual(report['workerHash'],sha256(study.WORKER.encode()).hexdigest())
        self.assertEqual(report['settingsMm'],list(SETTINGS))
        self.assertEqual(report['primary'],'nearest')
        self.assertEqual((report['drawings'],report['poses']),(128,60))
        for k in ('wearerKg','gearKg'):
            self.assertEqual(report[k],earlier[k])
        for k in ('physicalFit','adjustmentVerified','loadedMotion','actualPacking'):
            self.assertIsNone(report[k])
        rows = report['rows']
        self.assertEqual([r['rule'] for r in rows],['original','nearest','ceiling','standing'])
        ref,nearest,ceiling,standing = rows
        keys = ('changed','staticClear','gearMiss','geometry60','standing',
                'joint60','retained','gained','lost','priorStaticLoss','priorGearLoss','priorFloorLoss')
        self.assertEqual([tuple(r[k] for k in keys) for r in rows],[
            ( 0,118, 0,105,118,99,99,0,0,0,0,0),
            (81,115,11, 97,122,95,95,0,4,3,4,0),
            (81,116, 8,100,120,96,96,0,3,2,1,2),
            (83,120,10, 99,124,98,98,0,1,0,1,0)])
        for r in rows:
            self.assertEqual((r['storage60'],r['storageGearMiss'],r['priorStorageLoss']),(121,0,0))
        old, = [v for v in earlier['rows'] if v['case']=='trimmed']
        for k in ('joint60','geometry60','standing','storage60'):
            self.assertEqual(ref[k],old[k])
        self.assertEqual((ref['changed'],ref['gearMiss'],ref['storageGearMiss']),(0,0,0))
        self.assertEqual(ref['staticClear'],ref['standing'])
        self.assertEqual(nearest['changed'],ceiling['changed'])
        self.assertEqual(standing['priorStaticLoss'],0)
        self.assertGreaterEqual(standing['staticClear'],max(nearest['staticClear'],ceiling['staticClear']))
        for r in rows:
            with self.subTest(rule=r['rule']):
                self.assertEqual(r['retained']+r['lost'],ref['joint60'])
                self.assertEqual(r['retained']+r['gained'],r['joint60'])
                self.assertLessEqual(r['lost']+r['gained'],r['changed'])
                self.assertLessEqual(r['joint60'],min(r['geometry60'],r['storage60'],r['staticClear']))
                self.assertLessEqual(r['staticClear'],r['standing'])
                self.assertLessEqual(r['gained'],old['matched60']-old['joint60'])
                for score,miss,loss in [('geometry60','gearMiss','priorGearLoss'),
                                        ('storage60','storageGearMiss','priorStorageLoss')]:
                    self.assertLessEqual(0,ref[score]-r[score])
                    self.assertLessEqual(ref[score]-r[score],r[miss])
                    self.assertLessEqual(r[loss],ref[score]-r[score])
                self.assertLessEqual(r['priorFloorLoss'],r['priorStaticLoss'])
                losses = [r[k] for k in ('priorGearLoss','priorStorageLoss','priorFloorLoss')]
                self.assertLessEqual(max(*losses,r['priorStaticLoss']),r['lost'])
                self.assertLessEqual(r['lost'],sum(losses))


if __name__=='__main__':
    unittest.main()
