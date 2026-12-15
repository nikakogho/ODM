"""Offline checks using public aggregates, synthetic flags and position hashes only."""
from hashlib import sha256
import json
import unittest
from unittest.mock import MagicMock,patch

from scripts import nine_third_group as study


FROZEN = 'e7775e63be3cf0c2a1287e512ba45958774b94c6191581d36ef1a1278fc15d0e'


def digest(positions):
    return sha256(','.join(map(str,positions)).encode('ascii')).hexdigest()


class Selection(unittest.TestCase):
    def test_frozen_disjoint_block(self):
        # Hash public positions without opening any survey records. Check
        # digests instead of printing positions if the selection changes.
        prior = study.read('project/nine-trim-holdout.json')
        self.assertEqual((prior['seed'],prior['eligible']),('ODM-414:',5428))
        ranked = sorted((sha256(('ODM-414:'+str(i)).encode('ascii')).hexdigest(),i) for i in range(5428))
        order = [i for _,i in ranked]
        self.assertEqual(digest(order[128:256]),prior['selectionDigest'])
        self.assertEqual(digest(order[256:384]),FROZEN)
        selected = study.indices()
        self.assertEqual(len(selected),128)
        self.assertTrue(all(type(i) is int and 0<=i<5428 for i in selected))
        self.assertEqual(len(set(selected)),128)
        self.assertTrue(set(selected).isdisjoint(order[:256]))
        self.assertEqual(digest(selected),FROZEN)

    def test_reused_synthetic_person_or_drawing_is_rejected(self):
        survey = study.hold.pick.pilot.survey
        rig = survey.rig
        source = study.hold.indices()[0]
        target = study.indices()[0]
        def fake_measure(raw):
            return dict.fromkeys(rig.MM,raw['value'])|{'mass':800}
        def fake_population():
            return [rig.measure({'SubjectID':' dummy '+str(source if i==target and person else i)+' ',
                                 'value':source if i==target and drawing else i}) for i in range(5428)]
        with patch.object(rig,'measure',fake_measure),patch.object(survey,'survey',fake_population):
            person = drawing = False
            fresh = study.sample()
            self.assertEqual(len(fresh),128)
            self.assertTrue(all(set(r)=={'kg','profile'} and r['kg']==80 and
                                set(r['profile'])==set(rig.MM) for r in fresh))
            for person,drawing in [(True,False),(False,True)]:
                with self.assertRaises(ValueError):
                    study.sample()


class Storage(unittest.TestCase):
    def test_cell_ordinals_and_repeated_categories(self):
        masks = study.decode({'storage':[[10,0],[1],[0],[9],[1,9]]},2**10+2**9+3)
        self.assertEqual(masks,dict(body=1025,ends=2,harness=1,gear=512,guard=514))

    def test_invalid_cell_history(self):
        for cells in ([0,0],[-1],[1],[True],[0.0]):
            with self.subTest(cells=cells),self.assertRaises(ValueError):
                study.decode({'storage':[cells,[],[],[],[]]},5)
        for length in (4,6):
            with self.assertRaises(ValueError):
                study.decode({'storage':[[]]*length},5)

    def test_removing_a_surface_exposes_a_guard(self):
        # Keep only the middle two of four test cells. The third cell has a
        # bounding-box flag but no surface. It still needs the direct test.
        a = study.decode({'storage':[[0],[],[],[],[2]]},15)
        b = study.decode({'storage':[[0],[],[],[],[]]},15)
        old = study.study.classify((3,12),a,b)
        new = study.study.classify((2,4),a,b)
        self.assertEqual(old,{'surface','confirmed','body','28','56','left'})
        self.assertEqual(new,{'guardOnly'})
        report = study.hold.summarize('all',[old]*3,[new,new|{'inside'},new|{'unresolved'}])
        self.assertEqual(report['paired'],dict(bothBlocked=2,recovered=1,newlyLost=0,bothClear=0))
        self.assertEqual(report['trimmed']['released'],1)

    def test_direct_checks_share_only_identical_queries(self):
        empty = dict(L=[False,False],R=[False,False],labels=[],hits=[],storage=[[],[],[],[],[]])
        frame = dict(plane=160,minCos=1,maxEdge=0,maxAreaChange=0)
        for n in ('28','56'):
            mesh = [empty]*60
            # Surface in cell 0 only blocks the larger region, so the
            # guard candidates for this pose should exclude cell 0.
            mesh[0] = dict(empty,storage=[[0],[],[],[],[0,1]],hits=['item'])
            mesh[1] = dict(empty,storage=[[],[],[],[],[0,1]],labels=['panel'])
            mesh[59] = dict(empty,storage=[[],[],[],[],[1]],L=[False,n=='56'])
            frame[n] = mesh
        folder = MagicMock()
        args = dict(tasks=[{}],turns=[{}]*59)
        (folder/'4.json').read_bytes.return_value = json.dumps(
            dict(worker=study.HASH,digest=study.joint.earlier.digest(args),baseline=[frame]))
        records = [{}]*4+[dict(profile={},planeMm=160)]
        # The two grids confirm cell 1 on pose 0, disagree on which cell is
        # inside on pose 1, then report ambiguity on the last pose only.
        answers = [([1],[],{'inside':1})]*2
        answers += [([i],[],{'inside':1,'outside':1}) for i in (0,1)]
        answers += [([],[1],{'unresolved':1})]*2
        with patch.object(study.subprocess,'check_output',return_value=json.dumps(answers)) as worker:
            (row,),totals,gear,harness = study.classify(folder,(4,args),[(3,12),(2,4)],{},records)
        query = json.loads(worker.call_args.kwargs['input'])
        self.assertEqual(query['turns'],[None,*args['turns']])
        self.assertEqual(query['jobs'],[[0,j,n,cells] for j,cells in [(0,[1]),(1,[0,1]),(59,[1])]
                                         for n in (28,56)])
        self.assertEqual(totals,dict(meshFrames=6,cellTests=8,inside=4,outside=2,unresolved=2))
        self.assertEqual(gear,{(4,0,'item')})
        self.assertEqual(harness,{(4,1,'panel'),(4,59,'L hip / L thigh')})
        self.assertIn('confirmed',row[0][0])
        self.assertNotIn('inside',row[0][0])
        self.assertEqual(row[0][1],{'guardOnly','inside','confirmedInterior'})
        self.assertEqual(row[1],[{'guardOnly','inside'}]*2)
        self.assertEqual(row[59],[{'guardOnly','unresolved'}]*2)
        summary = study.hold.summarize('all',[row[-1][0]],[row[-1][1]])
        self.assertEqual(summary['original']['surface'],1)
        self.assertEqual(summary['trimmed']['confirmedInterior'],1)
        self.assertEqual(summary['paired']['bothBlocked'],1)


class AggregateChecks:
    def test_no_record_level_fields(self):
        d = self.data
        self.assertEqual(set(d),{'sources','eligible','seed','firstRank','lastRank','selectionDigest',
             'participantOverlap','profileOverlap','drawings','poses','pairedHash','workerHash',
             'controlMeshPoses','earlierStandingStepOverlap',
             'directHash','gearKg','wearerKg','originalCells','trimmedCells','baseline','storage60',
             'queries','rows','retained','gained','lost','scope','actualPacking','adjustmentVerified',
             'loadedMotion','physicalFit'})
        self.assertEqual((d['firstRank'],d['lastRank'],d['eligible'],d['seed']),(257,384,5428,'ODM-414:'))
        self.assertEqual(d['directHash'],sha256(study.hold.direct.WORKER.encode()).hexdigest())
        for key in ('originalCells','trimmedCells'):
            self.assertEqual(d[key],study.read('project/nine-holdout-complete.json')[key])
        q = d['queries']
        self.assertEqual(set(q),{'meshFrames','cellTests','inside','outside','unresolved'})
        self.assertTrue(all(type(v) is int and v>=0 for v in q.values()))
        self.assertTrue(q['meshFrames']<=128*60*2)
        self.assertTrue(q['meshFrames']<=q['cellTests']<=q['inside']+q['outside']+q['unresolved'])

    def test_matched_schedule_and_pins(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        for name,pin in d['sources'].items():
            self.assertNotIn('..',name)
            self.assertTrue(name.startswith(('project/','scripts/','desk/')))
            self.assertEqual(sha256((study.ROOT/name).read_bytes()).hexdigest(),pin,name)
        self.assertEqual(d['workerHash'],sha256(study.WORKER.encode()).hexdigest())
        self.assertEqual(d['selectionDigest'],FROZEN)
        self.assertNotEqual(d['selectionDigest'],self.previous['selectionDigest'])
        self.assertEqual((d['participantOverlap'],d['profileOverlap']),(0,0))
        self.assertEqual(d['drawings'],128)
        self.assertEqual(d['controlMeshPoses'],4)
        earlier = study.read('project/rig-coverage.json')
        self.assertIn('project/rig-coverage.json',d['sources'])
        self.assertEqual(earlier['sample_n'],d['eligible'])
        self.assertEqual(d['earlierStandingStepOverlap'],d['drawings'])
        self.assertEqual(d['poses'],self.previous['poses'])
        self.assertEqual(len({(p['clip'],p['frame']) for p in d['poses']}),60)
        self.assertEqual(d['wearerKg'],self.previous['wearerKg'])
        self.assertEqual(d['gearKg'],self.previous['gearKg'])
        self.assertRegex(d['pairedHash'],r'^[0-9a-f]{64}$')
        for key in ('actualPacking','physicalFit','adjustmentVerified','loadedMotion'):
            self.assertIsNone(d[key])

    def test_geometry_overlap(self):
        baseline = self.data['baseline']
        self.assertEqual(set(baseline),set(self.previous['baseline']))
        self.assertEqual(baseline['drawings'],128)
        overlap = baseline['both']
        self.assertTrue(0<=overlap<=min(baseline['gear'],baseline['harness']))
        self.assertEqual(baseline['geometryClear']+baseline['gear']+baseline['harness']-overlap,128)
        for kind in ('gear','harness'):
            counts = list(baseline[kind+'Labels'].values())
            self.assertTrue(all(type(v) is int and v>0 for v in counts))
            self.assertTrue(max(counts,default=0)<=baseline[kind]<=sum(counts))

    def test_storage_and_guards(self):
        d = self.data
        current = d['storage60']
        expected = study.read('project/nine-holdout-complete.json')['rows'][-1]
        self.assertEqual(set(current),set(expected))
        self.assertEqual(current['pose'],'all')
        for key in ('original','trimmed','paired'):
            self.assertEqual(set(current[key]),set(expected[key]))
            self.assertTrue(all(type(n) is int and 0<=n<=128 for n in current[key].values()))
        for key in ('original','trimmed'):
            v = current[key]
            self.assertEqual(v['drawings'],128)
            self.assertEqual(v['surface']+v['inside']+v['unresolved']+v['clear'],128)
            self.assertEqual(v['guardOnly'],v['inside']+v['unresolved']+v['released'])
            self.assertLessEqual(v['released'],v['clear'])
            self.assertLessEqual(v['confirmedInterior'],v['inside'])
            self.assertLessEqual(v['confirmed'],v['28']+v['56']-v['surface'])
            for fields in (('28','56'),('left','right'),('body','ends','gear','harness')):
                counts = [v[k] for k in fields]
                self.assertTrue(max(counts)<=v['surface']<=sum(counts))
        paired = current['paired']
        self.assertEqual(sum(paired.values()),128)
        self.assertEqual(paired['newlyLost'],0)
        self.assertEqual(paired['bothClear'],current['original']['clear'])
        self.assertEqual(paired['bothClear']+paired['recovered'],current['trimmed']['clear'])

    def test_joint_marginals(self):
        d = self.data
        self.assertCountEqual([r['case'] for r in d['rows']],['original','trimmed'])
        results = {r['case']:r for r in d['rows']}
        for case,row in results.items():
            self.assertEqual(set(row),set(self.previous['rows'][0]))
            self.assertTrue(all(type(n) is int and 0<=n<=128 for k,n in row.items() if k!='case'))
            self.assertEqual(row['geometry60'],d['baseline']['geometryClear'])
            self.assertEqual(row['storage60'],d['storage60'][case]['clear'])
            self.assertEqual(row['missGeometry']+row['geometry60'],128)
            self.assertEqual(row['missStorage']+row['matched60'],row['geometry60'])
            self.assertEqual(row['missStanding']+row['joint60'],row['matched60'])
            # Within storage passes split standing by baseline geometry.
            with_geometry = row['joint60']
            without = row['withoutGeometry']-with_geometry
            self.assertTrue(0<=without<=row['storage60']-row['matched60'])
            self.assertTrue(0<=row['standing']-row['withoutGeometry']<=128-row['storage60'])
            self.assertLessEqual(row['missStorage'],128-row['storage60'])
        old,new = results['original'],results['trimmed']
        self.assertEqual(d['retained']+d['lost'],old['joint60'])
        self.assertEqual(d['retained']+d['gained'],new['joint60'])
        self.assertTrue(0<=new['matched60']-old['matched60']<=d['storage60']['paired']['recovered'])
        self.assertLessEqual(d['retained']+d['gained']+d['lost'],new['matched60'])


class SyntheticAggregate(AggregateChecks,unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous = study.read('project/nine-holdout-joint.json')
        # Exercise the production aggregation without any raw inputs or
        # simulation. Gear and harness share one drawing, and standing loses
        # a previous pass even though the trimmed storage is a strict subset.
        def batch_result(folder,batch,pairs,grid,records):
            start,_ = batch
            flags = []
            for i in range(start,start+4):
                pair = [{'surface','body','28','left'} if i in hits else {'clear'}
                        for hits in ({1,2,3},{2})]
                flags.append([pair]*61)
            counts = dict(meshFrames=0,cellTests=0,inside=0,outside=0,unresolved=0)
            gear = {(0,0,'item'),(1,0,'item')} if not start else set()
            harness = {(start,start//4,'panel')} if start in (0,4) else set()
            return flags,counts,gear,harness
        scores = {k:[(61 if i==loss else 60,) for i in range(128)]
                  for k,loss in [('original',5),('trimmed',6)]}
        folder = MagicMock()
        (folder/'selection.txt').read_text.return_value = FROZEN
        with patch.object(study,'sample',return_value=[{}]*128), \
             patch.object(study,'verify_worker',return_value=4), \
             patch.object(study,'standing',return_value=scores), \
             patch.object(study,'classify',batch_result), \
             patch.object(study,'batches',return_value=[(i,{}) for i in range(0,128,4)]), \
             patch.object(study.joint.earlier.complete,'poses',return_value=cls.previous['poses']), \
             patch.object(study,'ThreadPoolExecutor') as executor:
            executor.return_value.__enter__.return_value.map = map
            cls.data,cls.private = study.evaluate(folder)

    def test_private_and_public_pairing(self):
        self.assertEqual(self.data['pairedHash'],sha256(self.private).hexdigest())
        profiles = json.loads(self.private)
        self.assertEqual([i for i,v in enumerate(profiles['originalJoint']) if not v],[0,1,2,3,4,5])
        self.assertEqual([i for i,v in enumerate(profiles['trimmedJoint']) if not v],[0,1,2,4,6])
        self.assertEqual((self.data['gained'],self.data['lost']),(2,1))


class Archive(AggregateChecks,unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.previous = study.read('project/nine-holdout-joint.json')


if __name__=='__main__':
    unittest.main()
