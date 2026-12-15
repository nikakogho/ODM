"""Offline checks for the extended ten-to-sixty pose holdout."""
from hashlib import sha256
import unittest

from scripts import nine_holdout_complete as study


class Synthetic(unittest.TestCase):
    def test_reject_incomplete_drawing_pose_or_pair(self):
        quiet = [{'clear'},{'clear'}]
        rows = [[quiet]*60 for _ in range(128)]
        for bad in (rows[:-1],rows[:-1]+[[quiet]*59],rows[:-1]+[[quiet]*59+[[{'clear'}]]]):
            with self.assertRaises(ValueError):
                study.summarize(bad)

    def test_precedence_across_block_boundaries(self):
        flags = [[[{'clear'},{'clear'}] for _ in range(60)] for _ in range(128)]
        hit = {'surface','left','body','28','56','confirmed'}
        flags[0][0][0] = hit
        flags[1][9] = [{'guardOnly','inside','confirmedInterior'}]*2
        flags[1][10] = [hit]*2
        flags[2][9] = [{'guardOnly','unresolved'}]*2
        flags[2][59] = [{'guardOnly','inside'},{'guardOnly'}]
        # Two grids on different poses do not confirm a surface crossing.
        flags[3][9][0] = {'surface','body','left','28'}
        flags[3][59] = [{'surface','body','left','56'}]*2
        flags[4][10][0] = {'guardOnly'}
        rows,additional,original51,first = study.summarize(flags)
        self.assertEqual([r['pose'] for r in rows[:-1] if r['original']['clear']<128],[0,9,10,59])
        for case,blocked,recovered in [(first,2,2),(additional,2,1),(original51,2,2),(rows[-1],3,1)]:
            self.assertEqual(case['paired'],dict(bothBlocked=blocked,recovered=recovered,
                                                newlyLost=0,bothClear=128-blocked-recovered))
        keys = ('surface','confirmed','guardOnly','inside','confirmedInterior','unresolved','released','clear')
        self.assertEqual(tuple(rows[-1]['original'][k] for k in keys),(3,2,2,1,0,0,1,124))
        self.assertEqual(tuple(rows[-1]['trimmed'][k] for k in keys),(2,1,1,0,0,1,0,125))


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.first = study.read('project/nine-trim-holdout.json')
        cls.schedule = study.read('project/nine-region-complete.json')

    def test_frozen_selection_and_pins(self):
        d = self.report
        self.assertEqual(d['sources'],study.sources())
        self.assertTrue({'project/nine-trim-holdout.json','project/nine-region-complete.json'}<=d['sources'].keys())
        for name,digest in d['sources'].items():
            self.assertTrue(name.startswith(('project/','scripts/','desk/')))
            self.assertNotIn('..',name)
            self.assertEqual(sha256((study.ROOT/name).read_bytes()).hexdigest(),digest,name)
        order = sorted(range(5428),key=lambda i:sha256(f'ODM-414:{i}'.encode()).digest())
        self.assertTrue(set(order[128:256]).isdisjoint(order[:128]))
        digest = sha256(','.join(map(str,order[128:256])).encode()).hexdigest()
        self.assertEqual(d['selectionDigest'],digest)
        self.assertEqual(digest,self.first['selectionDigest'])

    def test_aggregate_only(self):
        d = self.report
        unknown = {'physicalFit','actualPacking','loadedMotion','baseline','standingBalance'}
        self.assertEqual(set(d),unknown|{'sources','poses','drawings','selectionDigest','pairedHash',
                                        'workerHash','directHash','originalCells','trimmedCells','scope',
                                        'rows','additional','original51','queries'})
        self.assertRegex(d['pairedHash'],r'^[0-9a-f]{64}$')
        self.assertIsInstance(d['scope'],str)
        for name in unknown:
            self.assertIsNone(d[name])
        for k in ('drawings','workerHash','directHash','originalCells','trimmedCells'):
            self.assertEqual(d[k],self.first[k])
        self.assertEqual(d['drawings'],128)
        for pose in d['poses']:
            self.assertEqual(set(pose),{'clip','frame'})
        q = d['queries']
        self.assertEqual(set(q),{'meshFrames','cellTests','inside','outside','unresolved'})
        self.assertTrue(all(type(v) is int and v>=self.first['queries'][k] for k,v in q.items()))
        self.assertTrue(self.first['queries']['meshFrames']<q['meshFrames']<=128*60*2)
        self.assertTrue(q['meshFrames']<=q['cellTests']<=q['outside']+q['inside']+q['unresolved'])

    def test_schedule_and_first_ten(self):
        d = self.report
        self.assertEqual(d['poses'],self.schedule['poses'])
        self.assertEqual(len(set((p['clip'],p['frame']) for p in d['poses'])),60)
        self.assertEqual(d['poses'][:10],self.first['poses'])
        self.assertEqual(d['rows'][:10],self.first['rows'][:10])
        self.assertEqual([r['pose'] for r in d['rows']],[*range(60),'all'])
        self.assertEqual((d['additional']['pose'],d['original51']['pose']),('additional','original51'))

    def test_paired_and_direct_counts(self):
        d = self.report
        for row in [*d['rows'],d['additional'],d['original51']]:
            self.assertEqual(set(row),set(self.first['rows'][0]))
            for key in ('original','trimmed','paired'):
                self.assertEqual(set(row[key]),set(self.first['rows'][0][key]))
                self.assertTrue(all(type(v) is int and 0<=v<=128 for v in row[key].values()))
            for key in ('original','trimmed'):
                v = row[key]
                self.assertEqual(v['drawings'],128)
                self.assertEqual(v['guardOnly'],v['inside']+v['unresolved']+v['released'])
                self.assertEqual(v['surface']+v['inside']+v['unresolved']+v['clear'],128)
                self.assertLessEqual(v['released'],v['clear'])
                self.assertLessEqual(v['confirmedInterior'],v['inside'])
                self.assertLessEqual(v['confirmed'],v['28']+v['56']-v['surface'])
                for labels in (('28','56'),('left','right'),('body','ends','harness','gear')):
                    values = [v[k] for k in labels]
                    self.assertTrue(max(values)<=v['surface']<=sum(values))
            joint = row['paired']
            self.assertEqual(sum(joint.values()),128)
            self.assertEqual(joint['newlyLost'],0)
            self.assertEqual(joint['bothClear'],row['original']['clear'])
            self.assertEqual(joint['bothClear']+joint['recovered'],row['trimmed']['clear'])

    def check_union(self,whole,parts):
        for name in ('original','trimmed'):
            combined = whole[name]
            poses = [r[name] for r in parts]
            for k in ('surface','confirmed','body','ends','gear','harness','left','right','28','56'):
                values = [v[k] for v in poses]
                self.assertTrue(max(values)<=combined[k]<=sum(values))
            for k in ('guardOnly','inside','unresolved','confirmedInterior','released'):
                self.assertLessEqual(combined[k],sum(v[k] for v in poses))
            self.assertLessEqual(combined['clear'],min(v['clear'] for v in poses))
            self.assertLessEqual(128-combined['clear'],sum(128-v['clear'] for v in poses))
        self.assertLessEqual(whole['paired']['recovered'],sum(v['paired']['recovered'] for v in parts))

    def test_block_unions(self):
        rows = self.report['rows']
        extra,original = self.report['additional'],self.report['original51']
        self.check_union(extra,rows[10:60])
        self.check_union(original,[rows[0],extra])
        self.check_union(rows[-1],[self.first['rows'][-1],extra])
        self.check_union(rows[-1],[original,*rows[1:10]])


if __name__=='__main__':
    unittest.main()
