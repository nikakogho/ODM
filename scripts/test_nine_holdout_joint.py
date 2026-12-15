"""Check the independent 60-pose results using public aggregates only."""
from hashlib import sha256
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/f'nine-{name}.json').read_bytes())


class Synthetic(unittest.TestCase):
    def test_pose_duplicates_and_overlap(self):
        from scripts.nine_holdout_joint import count
        gear = {(1,0,'A'),(1,59,'A'),(2,0,'A'),(2,1,'B')}
        harness = {(2,50,'C'),(3,1,'C'),(3,1,'D')}
        self.assertEqual(count(gear,harness),dict(
            drawings=128,gear=2,harness=2,both=1,geometryClear=125,
            gearLabels={'A':2,'B':1},harnessLabels={'C':2,'D':1}))

    def test_priority_and_changed_passes(self):
        from scripts.nine_holdout_joint import combine
        geometry = {0,1,2,3,4}
        storage = dict(original={0,1,2,5},trimmed={0,1,2,3,5,6})
        def scores(passes):
            return [(60 if i in passes else 60.1,) for i in range(128)]
        standing = dict(original=scores({0,1,3,5,6}),trimmed=scores({1,2,3,5,6}))
        self.assertEqual(combine(geometry,storage,standing),dict(
            retained=1,lost=1,gained=2,rows=[
                dict(case='original',storage60=4,geometry60=5,standing=5,
                     matched60=3,joint60=2,withoutGeometry=3,missGeometry=123,
                     missStorage=2,missStanding=1),
                dict(case='trimmed',storage60=6,geometry60=5,standing=5,
                     matched60=4,joint60=3,withoutGeometry=5,missGeometry=123,
                     missStorage=1,missStanding=1)]))
        with self.assertRaises(ValueError):
            combine(geometry|{128},storage,standing)
        with self.assertRaises(ValueError):
            combine(geometry,dict(original={1},trimmed={2}),standing)
        with self.assertRaises(ValueError):
            combine(geometry,storage,dict(standing,trimmed=standing['trimmed'][:-1]))


class HoldoutJoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = read('holdout-joint')
        cls.complete = read('holdout-complete')
        cls.stance = read('holdout-stance')
        cls.first = read('trim-holdout')

    def test_same_drawings_and_schedule(self):
        r = self.report
        self.assertEqual(self.first['developmentOverlap'],0)
        self.assertEqual(r['drawings'],128)
        for study in (self.first,self.complete):
            self.assertEqual(study['selectionDigest'],r['selectionDigest'])
            self.assertEqual(study['drawings'],r['drawings'])
        self.assertEqual(r['poses'],read('region-joint')['poses'])
        self.assertEqual(r['poses'],self.complete['poses'])
        self.assertEqual(r['poses'][:10],self.first['poses'])
        self.assertEqual(len(r['poses']),60)
        self.assertEqual(len({(p['clip'],p['frame']) for p in r['poses']}),60)
        self.assertEqual(self.stance['wearerKg'],[60,120])
        for key in ('physicalFit','actualPacking','loadedMotion','adjustmentVerified'):
            self.assertIsNone(r[key])
        self.assertTrue({'project/nine-holdout-complete.json','project/nine-holdout-stance.json',
                         'scripts/nine_holdout_joint.py','scripts/nine_holdout_joint.js'}
                        <=r['sources'].keys())
        for path,digest in r['sources'].items():
            self.assertEqual(digest,sha256((ROOT/path).read_bytes()).hexdigest(),path)

    def test_baseline_union(self):
        self.assertGreater(self.report['controlMeshPoses'],2)
        self.assertEqual(self.report['controlMeshPoses']%2,0)
        full,first,extra = (self.report[key] for key in ('baseline','original51','additional9'))
        for b in (full,first,extra):
            self.assertEqual(b['drawings'],128)
            self.assertTrue(0<=b['both']<=min(b['gear'],b['harness']))
            self.assertEqual(128-b['geometryClear'],b['gear']+b['harness']-b['both'])
            for kind in ('gear','harness'):
                counts = b[kind+'Labels'].values()
                self.assertTrue(max(counts,default=0)<=b[kind]<=sum(counts))
        for kind in ('gear','harness'):
            self.assertTrue(max(first[kind],extra[kind])<=full[kind]<=first[kind]+extra[kind])
            key = kind+'Labels'
            self.assertEqual(full[key].keys(),first[key].keys()|extra[key].keys())
            for label,total in full[key].items():
                a,b = first[key].get(label,0),extra[key].get(label,0)
                self.assertTrue(max(a,b)<=total<=a+b)
        self.assertTrue(first['geometryClear']+extra['geometryClear']-128
                        <=full['geometryClear']<=min(first['geometryClear'],extra['geometryClear']))

    def test_sequential_exclusions(self):
        n = self.report['drawings']
        self.assertCountEqual([r['case'] for r in self.report['rows']],['original','trimmed'])
        for r in self.report['rows']:
            case = r['case']
            with self.subTest(case=case):
                old = next(row for row in self.stance['rows'] if row['case']==case)
                ten = old['matched']
                self.assertEqual(ten['drawings'],self.first['rows'][-1][case]['clear'])
                g,s,t = r['geometry60'],r['storage60'],r['standing']
                m,w,j = r['matched60'],r['withoutGeometry'],r['joint60']
                self.assertEqual(g,self.report['baseline']['geometryClear'])
                self.assertEqual(s,self.complete['rows'][-1][case]['clear'])
                self.assertEqual(t,old['all128']['pass60'])
                self.assertTrue(all(type(v) is int and 0<=v<=n for v in (g,s,t,m,w,j)))
                self.assertEqual((r['missGeometry'],r['missStorage'],r['missStanding']),
                                 (n-g,g-m,m-j))
                # Partition storage passes by the two other checks, then
                # verify the remaining marginals fit inside storage failures.
                self.assertTrue(all(v>=0 for v in (j,m-j,w-j,s-m-w+j)))
                self.assertTrue(0<=g-m<=n-s)
                self.assertTrue(0<=t-w<=n-s)
                # The extra fifty poses did not exclude any additional
                # drawings in either case. Only geometry may now reduce passes.
                self.assertEqual(s,ten['drawings'])
                self.assertEqual(w,ten['pass60'])

    def test_paired_transfer(self):
        r = self.report
        cases = {row['case']:row for row in r['rows']}
        old,new = cases['original'],cases['trimmed']
        # Every original 60-pose joint pass also passed the earlier ten.
        # Trimming retained those standing passes and every 60-pose
        # storage pass. The same geometry screen applies to both regions.
        self.assertEqual(self.stance['lost'],0)
        self.assertEqual(self.complete['rows'][-1]['paired']['newlyLost'],0)
        self.assertEqual(r['lost'],0)
        self.assertEqual(r['retained'],old['joint60'])
        self.assertEqual(r['gained'],new['joint60']-old['joint60'])
        self.assertTrue(0<=r['gained']<=new['withoutGeometry']-old['withoutGeometry'])
        self.assertTrue(0<=new['matched60']-old['matched60']<=new['storage60']-old['storage60'])
