"""Volume, clock, nested geometry and one-frame replay for the centred trim."""
from importlib.util import find_spec
import json
from math import prod
import subprocess
import unittest

from scripts import nine_box_trim as study


class Trim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.old = study.read(study.prior.OUTPUT)
        cls.hit = cls.data['found']

    def test_one_uniform_scale(self):
        a,b = self.old['box'],self.data['box']
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['originalL'],a['litres'])
        self.assertEqual(b['litres'],1.9)
        self.assertAlmostEqual(prod(b['mm']),1_900_000)
        self.assertAlmostEqual(a['litres']*b['scale']**3,1.9)
        for i in range(3):
            x,y = a['lo'][i],a['hi'][i]
            u,v = b['lo'][i],b['hi'][i]
            self.assertTrue(x<u<v<y)
            self.assertAlmostEqual(u+v,x+y)
            self.assertAlmostEqual((v-u)/(y-x),b['scale'])
            self.assertAlmostEqual(b['mm'][i],self.data['stepMm']*(v-u))

    def test_partial_capacity_only(self):
        budget, = [r for r in study.read(study.SCOPE)['rows'] if r['carriedM']==10]
        self.assertEqual(self.data['comparisonM'],budget['carriedM'])
        self.assertEqual(self.data['largestSampledL'],max(budget['sampledL']))
        self.assertEqual(self.data['largestCoveredL'],max(budget['boundedL']))
        self.assertAlmostEqual(self.data['remainingMl'],1900-1000*max(budget['boundedL']))
        self.assertTrue(3.5<self.data['remainingMl']<3.6)
        for k in ('physicalFit','loadedMotion','continuousClearance','allTicksUpperL'):
            self.assertIsNone(self.data[k])

    def test_omitted_clock(self):
        r = self.hit
        self.assertEqual((r['clip'],r['frame'],r['index'],r['shape']),('01_04',810,4113,'short'))
        self.assertEqual(self.data['eligible'],7182)
        self.assertEqual(self.data['screened'],dict(short=r['index']+1,middle=0,tall=0))
        self.assertGreater(r['index'],self.old['found']['index'])
        windows = {(e['clip'],e['frame']+d) for row in study.read('project/nine-hand-review.json')['rows']
                   for e in row['events'] for d in e['sampledOffsets']}
        self.assertNotIn((r['clip'],r['frame']),windows)
        self.assertNotEqual(r['frame']%12,0)
        self.assertEqual(self.data['unmatched'],[])
        self.assertNotIn('pose',r)

    def test_enclosing_control(self):
        r,control = self.hit,self.data['enclosingControl']
        for k in ('shape','clip','frame','poseDigest'):
            self.assertEqual(r[k],control[k])
        self.assertCountEqual(r['common'],['R hand','R thumb','R forearm'])
        for n in ('coarse','fine'):
            self.assertGreater(r[n]['R thumb']['insideMm'],5.)
            for label in r['common']:
                self.assertGreater(r[n][label]['insideMm'],0)
                self.assertLess(r[n][label]['insideMm'],control[n][label]['insideMm'])

    def test_cached_frame_with_whole_box_check(self):
        clips = study.read('project/rig-poses.json')['hashes']
        if not all(find_spec(k) for k in ('numpy','ezc3d')) or not all(
                (study.ROOT/'tmp/pose-study'/(c+'.c3d')).is_file() for c in clips):
            self.skipTest('Requires the cached motion study')
        r = self.hit
        target = study.prior.records()[r['index']]
        self.assertEqual((target['clip'],target['frame']),(r['clip'],r['frame']))
        p, = [p for p in study.read('project/rig-profiles.json')['profiles'] if p['id']==r['shape']]
        box = self.data['box']
        self.assertEqual(study.scan([p],[target],box)['found'],dict(r,index=0))
        original = study.prior.witness
        args = dict(tasks=[p],turns=[target['pose']],tests=dict(box=box),
                    layout=original.grid.e.prior.pair.cases.prior.rows.geometry('LBD',10))
        records = json.loads(subprocess.check_output(['node','-e',original.WORKER],cwd=study.ROOT,
                             input=json.dumps(args,allow_nan=False),text=True,timeout=20))
        self.assertEqual([v['mesh'] for v in records],[28,56])
        for record in records:
            self.assertCountEqual(record['body'],[[0,part] for part in r['common']])


if __name__=='__main__':
    unittest.main()
