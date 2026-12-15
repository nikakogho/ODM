"""Offline checks for a frozen, disjoint 128-drawing storage comparison."""
from hashlib import sha256
import json
import unittest
from unittest.mock import MagicMock,patch

from scripts import nine_trim_holdout as study


FROZEN = '500ecb236f134ca6b3fb5ead9de9c3ef1358b4d6d65aa4a5a1bde9bf8a5d075c'


class Selection(unittest.TestCase):
    def test_second_block_of_fixed_order(self):
        # Only public positions in the ordering are needed, never the profiles.
        ranked = sorted((sha256(('ODM-414:'+str(i)).encode('ascii')).hexdigest(),i) for i in range(5428))
        fitting = {i for _,i in ranked[:128]}
        expected = [i for _,i in ranked[128:256]]
        selected = study.indices()
        self.assertEqual(selected,expected)
        self.assertEqual(len(set(selected)),128)
        self.assertFalse(fitting.intersection(selected))
        self.assertEqual(sha256(','.join(map(str,selected)).encode('ascii')).hexdigest(),FROZEN)

    def test_direct_flags_and_precedence(self):
        quiet = [{'clear'} for _ in range(123)]
        old = [{'surface','body','confirmed'}, {'surface','guardOnly','inside'},
               {'guardOnly','inside','unresolved'}, {'guardOnly','unresolved'}, {'guardOnly'}]
        new = [{'surface','body'}, {'guardOnly','inside'}, {'guardOnly'}, {'clear'}, {'guardOnly'}]
        result = study.summarize('all',old+quiet,new+quiet)
        for name,expected in [('original',(2,1,3,1,1,124)),('trimmed',(1,0,3,1,0,126))]:
            keys = ('surface','confirmed','guardOnly','inside','unresolved','clear')
            self.assertEqual(tuple(result[name][k] for k in keys),expected)
        self.assertEqual(result['paired'],dict(bothBlocked=2,recovered=2,newlyLost=0,bothClear=124))
        reverse = study.summarize('all',new+quiet,old+quiet)
        self.assertEqual(reverse['paired'],dict(bothBlocked=2,recovered=0,newlyLost=2,bothClear=124))

    def test_confirmed_interior_requires_one_cell_on_both_meshes(self):
        # Mock all worker and cache data. Both regions retain cell 0, only
        # the larger one retains cell 1. Use different witnesses on pose 1.
        mesh = [['0','0','0','0','3']]*3+[['0']*5]*7
        row = {'byMesh':{'28':mesh,'56':mesh}}
        args = {'tasks':[{}],'turns':[None]*10}
        folder = MagicMock()
        (folder/'0.json').read_bytes.return_value = json.dumps({
            'worker':study.study.HASH,'digest':study.study.replay.DIGEST(args),'rows':[row]})
        answers = [([i],[],{'inside':1,'outside':1}) for i in (1,1,0,1)]
        answers += [([],[0],{'outside':1,'unresolved':1})]*2
        with patch.object(study.subprocess,'check_output',return_value=json.dumps(answers)):
            (poses,),counts = study.classify(folder,(0,args),[(3,12),(1,8)],{})
        self.assertEqual(counts['cellTests'],12)
        self.assertEqual(poses[0],[{'guardOnly','inside','confirmedInterior'},{'guardOnly'}])
        self.assertEqual(poses[1],[{'guardOnly','inside'}]*2)
        self.assertEqual(poses[2],[{'guardOnly','unresolved'}]*2)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_source_and_pose_identity(self):
        pins = self.data['sources']
        self.assertEqual(pins,study.sources())
        for name,digest in pins.items():
            self.assertTrue(name.startswith(('project/','scripts/','desk/')))
            self.assertNotIn('..',name)
            self.assertEqual(sha256((study.ROOT/name).read_bytes()).hexdigest(),digest,name)
        baseline = study.read('project/nine-region-transfer.json')
        self.assertEqual(self.data['workerHash'],baseline['workerHash'])
        self.assertEqual(self.data['directHash'],sha256(study.direct.WORKER.encode()).hexdigest())
        self.assertEqual(self.data['poses'],baseline['poses'])
        self.assertEqual(len(set((p['clip'],p['frame']) for p in self.data['poses'])),10)
        self.assertEqual([r['pose'] for r in self.data['rows']],[*range(10),'all'])

    def test_aggregate_only(self):
        d = self.data
        unknown = {'baseline','standingBalance','loadedMotion','physicalFit','actualPacking'}
        self.assertEqual(set(d),unknown|{'sources','eligible','seed','firstRank','lastRank','selectionDigest',
                            'developmentOverlap','drawings','poses','workerHash','directHash','originalCells',
                            'trimmedCells','rows','queries','scope'})
        for key in unknown:
            self.assertIsNone(d[key])
        self.assertEqual((d['eligible'],d['seed'],d['selectionDigest']),(5428,'ODM-414:',FROZEN))
        self.assertEqual((d['firstRank'],d['lastRank'],d['drawings'],d['developmentOverlap']),(129,256,128,0))
        q = d['queries']
        self.assertEqual(set(q),{'meshFrames','cellTests','outside','inside','unresolved'})
        self.assertTrue(all(type(x) is int and x>=0 for x in q.values()))
        self.assertTrue(0<q['meshFrames']<=128*10*2)
        self.assertTrue(q['meshFrames']<=q['cellTests']<=q['inside']+q['outside']+q['unresolved'])

    def test_frozen_subset(self):
        old = study.read('project/nine-region.json')
        new = study.read('project/nine-region-trim.json')
        for key in ('dims','stepMm','originMm'):
            self.assertEqual(old[key],new[key])
        full,subset = [set(map(tuple,d['cells'])) for d in (old,new)]
        self.assertLess(subset,full)
        self.assertEqual((self.data['originalCells'],self.data['trimmedCells']),(len(full),len(subset)))

    def test_direct_classification(self):
        for row in self.data['rows']:
            for name in ('original','trimmed'):
                v = row[name]
                keys = {'drawings','surface','confirmed','guardOnly','inside','unresolved','clear'}
                self.assertLessEqual(keys,set(v))
                self.assertLessEqual(set(v)-keys,{'released','confirmedInterior','body','ends','gear',
                                                  'harness','left','right','28','56'})
                self.assertTrue(all(type(x) is int and 0<=x<=128 for x in v.values()))
                self.assertEqual(v['drawings'],128)
                self.assertLessEqual(v['confirmed'],v['surface'])
                self.assertLessEqual(v['surface']+v['guardOnly'],128)
                # A guard alone does not certify containment. Keep ambiguous
                # cases separate from both released and definitely inside.
                self.assertLessEqual(v['inside']+v['unresolved'],v['guardOnly'])
                released = v['guardOnly']-v['inside']-v['unresolved']
                if 'released' in v:
                    self.assertEqual(v['released'],released)
                if 'confirmedInterior' in v:
                    self.assertLessEqual(v['confirmedInterior'],v['inside'])
                self.assertEqual(v['clear'],128-v['surface']-v['guardOnly']+released)
                for group in (('28','56'),('left','right'),('body','ends','harness','gear')):
                    counters = [v[k] for k in group]
                    self.assertTrue(max(counters)<=v['surface']<=sum(counters))
                self.assertLessEqual(v['confirmed'],v['28']+v['56']-v['surface'])

    def test_paired_marginals(self):
        for row in self.data['rows']:
            self.assertEqual(set(row),{'pose','original','trimmed','paired'})
            old,new,joint = row['original'],row['trimmed'],row['paired']
            self.assertEqual(set(joint),{'bothBlocked','recovered','newlyLost','bothClear'})
            self.assertTrue(all(type(x) is int and 0<=x<=128 for x in joint.values()))
            self.assertEqual(sum(joint.values()),128)
            self.assertEqual(joint['bothClear']+joint['newlyLost'],old['clear'])
            self.assertEqual(joint['bothClear']+joint['recovered'],new['clear'])
            self.assertEqual(joint['newlyLost'],0)
            for key in ('confirmed','surface'):
                self.assertLessEqual(new[key],old[key])

    def test_per_drawing_union(self):
        rows = self.data['rows']
        for name in ('original','trimmed'):
            combined = rows[-1][name]
            poses = [r[name] for r in rows[:-1]]
            for flag in ('surface','confirmed'):
                values = [v[flag] for v in poses]
                self.assertTrue(max(values)<=combined[flag]<=sum(values))
            self.assertLessEqual(combined['clear'],min(v['clear'] for v in poses))
            self.assertLessEqual(128-combined['clear'],sum(128-v['clear'] for v in poses))
            for flag in ('guardOnly','inside','unresolved'):
                self.assertLessEqual(combined[flag],sum(v[flag] for v in poses))
        self.assertLessEqual(rows[-1]['paired']['recovered'],sum(r['paired']['recovered'] for r in rows[:-1]))


if __name__=='__main__':
    unittest.main()
