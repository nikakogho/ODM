"""Offline reconciliation of the fixed region, baseline fit and floor checks."""
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/f'nine-{name}.json').read_bytes())


class Synthetic(unittest.TestCase):
    def test_same_cell_same_pose_agreement(self):
        from scripts import nine_region_joint as study
        # On the first four drawings both meshes detect an interior cell.
        # Only the first and fourth agree on location and time. A later
        # surface crossing takes priority over the fourth drawing's interior.
        rows = []
        for i in range(6):
            meshes = {k:[['0']*5 for _ in range(50)] for k in ('28','56')}
            meshes['28'][0][-1] = '1'
            if i<4:
                meshes['56'][int(i==1)][-1] = '2' if i==2 else '1'
            if i==3:
                meshes['28'][1][0] = '1'
            rows.append(dict(byMesh=meshes))
        args = dict(tasks=[{} for _ in rows],turns=[None]*50)
        region = dict(cells=[[0,0,0],[1,0,0]],dims=[4,1,1],originMm=[0,0,0],stepMm=1)
        raw = dict(worker=study.study.HASH,digest=study.digest(args),rows=rows)
        folder = MagicMock()
        folder.__truediv__.return_value.read_bytes.return_value = json.dumps(raw).encode()

        def respond(command,*,input,**kwargs):
            checks = []
            for i,_,_,cells in json.loads(input)['jobs']:
                totals = dict(inside=int(i<4),unresolved=int(i==4),outside=int(i==5))
                checks.append([cells if i<4 else [],cells if i==4 else [],totals])
            return json.dumps(checks)

        with patch.object(study.subprocess,'check_output',side_effect=respond):
            result = study.additional((0,args),folder,region)
        flags = result['flags']
        self.assertEqual([r['confirmedInterior'] for r in flags],[1,0,0,0,0,0])
        self.assertEqual([r['inside'] for r in flags],[1,1,1,0,0,0])
        self.assertEqual(flags[3]['surface'],1)
        self.assertEqual(flags[4]['unresolved'],1)
        self.assertEqual(flags[5]['released'],1)


class Joint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read('region-joint')
        cls.surface = read('region-complete')
        cls.first = read('region-interior')
        cls.stance, = [r for r in read('region-stance')['rows'] if r['case']=='joint']

    def test_pose_and_source_identity(self):
        poses = self.report['poses']
        self.assertEqual(poses,self.surface['poses'])
        self.assertEqual(poses[:10],self.first['poses'])
        self.assertEqual(len(poses),60)
        self.assertEqual(len({(p['clip'],p['frame']) for p in poses}),60)
        self.assertEqual(poses[10],dict(clip='synthetic',frame=1))
        for k in ('physicalFit','loadedMotion','actualPacking','adjustmentVerified'):
            self.assertIsNone(self.report[k])
        self.assertTrue({'project/nine-region-complete.json','project/nine-region-interior.json',
                         'project/nine-region-stance.json','scripts/nine_region_joint.py'}<=self.report['sources'].keys())
        for path,digest in self.report['sources'].items():
            self.assertEqual(digest,sha256((ROOT/path).read_bytes()).hexdigest())

    def test_remaining_fifty(self):
        results = self.report['additional']
        for group,n in (('controls',3),('all',128),('prior',108)):
            r = results[group]
            old = self.surface['additional'][group]
            self.assertEqual(r['drawings'],n)
            self.assertTrue(all(type(v) is int and 0<=v<=n for v in r.values()))
            self.assertEqual(r['surface'],old['surface'])
            self.assertEqual(r['guardOnly'],old['guardOnly'])
            self.assertEqual(r['guardOnly'],r['inside']+r['unresolved']+r['released'])
            self.assertLessEqual(r['confirmedInterior'],r['inside'])
            self.assertEqual(r['clear'],old['clear']+r['released'])
            self.assertEqual(r['surface']+r['inside']+r['unresolved']+r['clear'],n)
        self.assertEqual(results['controls']['clear'],3)
        for k,v in results['prior'].items():
            self.assertTrue(0<=results['all'][k]-v<=20)
        queries = self.report['queries']
        self.assertCountEqual(queries,('inside','outside','unresolved'))
        guards = sum(r[group]['guardOnly'] for r in self.surface['rows'][10:60] for group in ('all','controls'))
        tests,jobs = self.report['cellTests'],self.report['meshFrames']
        self.assertTrue(guards<=jobs<=2*guards)
        self.assertTrue(jobs<=tests<=jobs*2*self.surface['cellsPerSide'])
        self.assertTrue(tests<=sum(queries.values())<=18*tests)
        for k in ('all','controls'):
            r = results[k]
            self.assertGreaterEqual(queries['inside'],r['inside']+r['confirmedInterior'])
            self.assertGreaterEqual(queries['outside'],r['released'])
            self.assertGreaterEqual(queries['unresolved'],r['unresolved'])

    def test_earlier_stance_and_new_losses(self):
        extra = self.report['extra']
        self.assertEqual(extra['band'],read('band-survey')['extraHarness']['affected'])
        self.assertEqual(extra['hand3817'],read('band-transfer')['extraHarness']['affected'])
        self.assertTrue(0<=extra['hand3818']<=128)
        rows = self.report['rows']
        self.assertCountEqual(rows,('all','prior'))
        for group,total,matched in (('all','all128','matched'),('prior','prior108','priorMatched')):
            r = rows[group]
            n = self.stance[total]['drawings']
            ten = self.first['rows'][-1][group]
            extra_storage = self.report['additional'][group]
            self.assertEqual(r['drawings'],n)
            self.assertEqual(r['storage10'],ten['clear'])
            self.assertEqual(r['standing'],self.stance[total]['pass60'])
            self.assertEqual(r['previousJoint'],self.stance[matched]['pass60'])
            self.assertEqual(r['geometry51'],self.stance['geometry']['drawings'] if group=='all' else n)
            self.assertTrue(0<=r['geometry51']-r['geometry60']<=sum(extra.values()))
            self.assertLessEqual(r['storage60'],min(r['storage10'],extra_storage['clear']))
            self.assertGreaterEqual(r['storage60'],r['storage10']+extra_storage['clear']-n)
            # A surface failure can appear in both pose sets. Count their union once.
            exterior_clear = n-self.surface['rows'][-1][group]['surface']
            uncertain = sum(d['inside']+d['unresolved'] for d in (ten,extra_storage))
            self.assertTrue(exterior_clear-uncertain<=r['storage60']<=exterior_clear)
            self.assertLessEqual(r['matched60'],self.stance[matched]['drawings'])
            self.assertLessEqual(r['joint60'],r['previousJoint'])
            self.assertLessEqual(r['previousJoint']-r['joint60'],
                                 r['geometry51']-r['geometry60']+r['storage10']-r['storage60'])

    def test_sequential_exclusions(self):
        rows = self.report['rows']
        for r in rows.values():
            n = r['drawings']
            self.assertTrue(all(type(v) is int and 0<=v<=n for v in r.values()))
            self.assertEqual(n-r['missGeometry'],r['geometry60'])
            self.assertEqual(r['geometry60']-r['missStorage'],r['matched60'])
            self.assertEqual(r['matched60']-r['missStanding'],r['joint60'])
            self.assertLessEqual(r['matched60'],r['storage60'])
            self.assertLessEqual(r['joint60'],r['standing'])
            self.assertLessEqual(r['missStorage'],n-r['storage60'])
            self.assertLessEqual(r['missStanding'],n-r['standing'])
        for key,count in rows['prior'].items():
            self.assertTrue(0<=rows['all'][key]-count<=20)
