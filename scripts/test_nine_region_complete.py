"""Offline checks for the 60-pose shared-region survey."""
from collections import Counter
from hashlib import sha256
import unittest

from scripts import nine_region_complete as study


COHORTS = {'controls':3,'all':128,'prior':108}
COUNTS = {'drawings','surface','confirmed','guardOnly','clear','body','ends',
          'harness','gear','left','right','28','56'}


class Synthetic(unittest.TestCase):
    def test_drawing_union_and_frame_boundaries(self):
        # 3 controls precede the survey. The last 20 survey drawings are
        # outside the earlier pass cohort. Separate hits at the boundaries
        # distinguish standing, the nine failures, the step and the last turn.
        def mask(bit=0):
            return dict(body=bit,ends=0,harness=0,gear=0,guard=0)
        quiet = (mask(),mask())
        old = [[quiet]*10 for _ in range(131)]
        new = [[quiet]*50 for _ in range(131)]
        old[3][0] = mask(1),mask(1)
        old[4][9] = mask(1),mask()
        new[4][0] = mask(),mask(1)
        new[5][49] = mask(2),mask(2)
        old[-1][1] = mask(2),mask(2)
        region = dict(dims=[2,1,1],cells=[[0,0,0]])
        rows,extra,original,first = study.summarize(old,new,set(range(108)),region)
        self.assertEqual([i for i,r in enumerate(rows[:-1]) if r['all']['surface']],[0,1,9,10,59])
        self.assertEqual([r['all']['surface'] for r in (first,extra,original,rows[-1])],[3,2,3,4])
        self.assertEqual(rows[-1]['prior']['surface'],3)
        self.assertEqual(rows[-1]['controls']['clear'],3)
        self.assertEqual(rows[-1]['all']['confirmed'],3)
        self.assertEqual(original['all']['confirmed'],2)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.previous = study.read('project/nine-region-transfer.json')

    def test_pins_and_previous_frames(self):
        data = self.report
        self.assertEqual(data['sources'],study.sources())
        self.assertIn('project/nine-region-transfer.json',data['sources'])
        for name,digest in data['sources'].items():
            self.assertEqual(sha256((study.ROOT/name).read_bytes()).hexdigest(),digest,name)
        for key in ('workerHash','cellsPerSide','perSideL'):
            self.assertEqual(data[key],self.previous[key])
        for key in ('poses','rows'):
            self.assertEqual(data[key][:10],self.previous[key][:10])
        self.assertEqual([r['pose'] for r in data['rows']],[*range(60),'all'])
        self.assertEqual(data['additional']['pose'],'additional')
        self.assertEqual(data['original51']['pose'],'original51')

    def test_recording_identities(self):
        clock = [(p['clip'],p['frame']) for p in self.report['poses']]
        self.assertEqual(len(clock),60)
        self.assertEqual(len(set(clock)),60)
        self.assertEqual([clock[0],clock[10]],[('synthetic',0),('synthetic',1)])
        counts = study.read('project/rig-poses.json')['counts']
        for clip,i in clock:
            if clip!='synthetic':
                self.assertTrue(type(i) is int and 0<=i<counts[clip]['total'])
        survey = study.read('project/nine-turn-pair.json')
        scheduled = study.read('project/rig-replay.json')
        left = survey['leftCount']
        self.assertEqual((left,survey['rightCount'],survey['poses']),(25,24,51))
        for side,frames in [('left',clock[11:11+left]),('right',clock[11+left:])]:
            self.assertEqual(Counter(clip for clip,_ in frames),survey['recordings'][side])
            self.assertEqual(frames,sorted(frames))
            self.assertTrue(all(f%scheduled['stride']==scheduled['start'] for _,f in frames))

    def test_partitions_and_subsets(self):
        d = self.report
        for row in [*d['rows'],d['additional'],d['original51']]:
            self.assertEqual(set(row),{'pose',*COHORTS})
            self.assertEqual(row['controls']['surface'],0)
            for name,n in COHORTS.items():
                counts = row[name]
                self.assertEqual(set(counts),COUNTS)
                self.assertTrue(all(type(v) is int and 0<=v<=n for v in counts.values()))
                self.assertEqual(counts['drawings'],n)
                hits = counts['surface']
                self.assertEqual(hits+counts['guardOnly']+counts['clear'],n)
                self.assertLessEqual(counts['confirmed'],counts['28']+counts['56']-hits)
                for group in (('28','56'),('left','right'),('body','ends','harness','gear')):
                    values = [counts[k] for k in group]
                    self.assertTrue(max(values)<=hits<=sum(values))
            for key in COUNTS:
                self.assertTrue(0<=row['all'][key]-row['prior'][key]<=20)

    def check_union(self,aggregate,parts):
        for cohort,n in COHORTS.items():
            overall = aggregate[cohort]
            for key in COUNTS-{'drawings','clear','guardOnly'}:
                counts = [p[cohort][key] for p in parts]
                self.assertTrue(max(counts)<=overall[key]<=min(n,sum(counts)),(cohort,key))
            clear = [r[cohort]['clear'] for r in parts]
            self.assertTrue(n-sum(n-v for v in clear)<=overall['clear']<=min(clear))
            self.assertLessEqual(overall['guardOnly'],sum(r[cohort]['guardOnly'] for r in parts))

    def test_union_of_pose_sets(self):
        d = self.report
        rows = d['rows']
        extra,original = d['additional'],d['original51']
        self.check_union(extra,rows[10:60])
        self.check_union(original,[rows[0],extra])
        self.check_union(rows[-1],[self.previous['rows'][-1],extra])
        self.check_union(rows[-1],[original,*rows[1:10]])

    def test_no_private_records(self):
        self.assertEqual(set(self.report),{'sources','poses','workerHash','perSideL','cellsPerSide',
                                          'rows','additional','original51','scope','adjustmentVerified',
                                          'physicalFit','actualPacking','loadedMotion'})
        for pose in self.report['poses']:
            self.assertEqual(set(pose),{'clip','frame'})
        for key in ('physicalFit','actualPacking','adjustmentVerified','loadedMotion'):
            self.assertIsNone(self.report[key])
        for path in self.report['sources']:
            self.assertTrue(path.startswith(('project/','scripts/')))
            self.assertNotIn('..',path)


if __name__=='__main__':
    unittest.main()
