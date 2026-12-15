"""Offline controls for the limits of the equal-volume drawing screen."""
from itertools import product
from math import cos, sin, prod
import subprocess
from types import SimpleNamespace
import unittest

from scripts import nine_space_audit as study


class SpaceAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_missing_cap_counterexample(self):
        # A narrow box straddles a tube end without touching its side.
        case = """
        const mesh=m.surface('tube','body','',[-1,1].map(y=>
          [[-1,y,-1],[1,y,-1],[1,y,1],[-1,y,1]]),true);
        const box={center:[0,1,0],axes:[m.X,m.Y,m.Z],half:[.1,.1,.1]};
        if(c.crosses(box,mesh)||!c.crosses(box,cap(mesh,4)))throw Error('End cap missed');
        """
        subprocess.run(['node','-e',study.WORKER+case],input='{"profiles":[],"poses":[]}',
                       text=True,capture_output=True,check=True,timeout=20,cwd=study.ROOT)

    def test_planes_in_local_frame(self):
        # At a nonzero lower angle the forward direction has an upward
        # component in local coordinates. Check the extreme corners directly.
        m = SimpleNamespace(lower=(.2,0.),wall=2.,flat=.12)
        q = dict(y=1.,z=1.4,lower=.32)
        wall,floor = study.clearances(m,q,[[[-1,1],[-30,70],[10,60]]])
        self.assertAlmostEqual(wall,600-200*sin(.32)-70*sin(.20)-60*cos(.20))
        self.assertAlmostEqual(floor,1000+200*cos(.32)-30*cos(.20)-60*sin(.20))

    def test_equal_volumes_and_controls(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        for k in ('physicalFit','loadedMotion','continuousClearance'):
            self.assertIsNone(d[k])
        ref = study.read('project/nine-place.json')
        poses = {(r['shape'],r['variant']):r for r in ref['rows']}
        self.assertCountEqual([(r['shape'],r['variant']) for r in d['rows']],poses.keys())
        for r in d['rows']:
            base = poses[r['shape'],r['variant']]
            dims = [[b-a for a,b in box] for box in r['boundsMm']]
            self.assertAlmostEqual(sum(prod(size) for size in dims),ref['reserveL']*1e6)
            for box,limits in zip(base['boxes'],r['boundsMm'],strict=True):
                scale = next(p['stature']/640 for p in study.read('project/rig-profiles.json')['profiles']
                             if p['id']==r['shape'])
                for j,(low,high) in enumerate(limits):
                    self.assertAlmostEqual((low+high)/2,(box['center'][j]-[0,57,0][j])*scale)
            self.assertEqual([c['mesh'] for c in r['checks']],[28,56])
            for c in r['checks']:
                self.assertEqual(c['poses'],51)
                self.assertEqual(c['parts'],18*51*len(dims))
                self.assertEqual(c['bodyHits'],base['byMesh'][str(c['mesh'])]['body'])
                self.assertEqual((c['legHits'],c['extraCapHits'],c['possibleContainment']),(0,0,0))

    def test_wall_comparison_scope(self):
        for r in self.data['rows']:
            self.assertEqual([q['kg'] for q in r['planes']], [] if r['shape']=='middle' else [60,120])
            for p in r['planes']:
                self.assertEqual(p['poses'],202)
                self.assertGreater(p['minWallMm'],135)
                self.assertGreater(p['minFloorMm'],847)
        views = self.data['standing']
        self.assertCountEqual([(q['kg'],q['shape'],q['mesh']) for q in views],
                              product((60,120),('short','tall'),(28,56)))
        for q in views:
            self.assertGreater(q['standingGapMm'],0)
            self.assertTrue(470<q['wallFromJointMm']<471)
            self.assertEqual(q['posesPastWall'],27 if q['shape']=='short' else 40)
            self.assertEqual('L foot' in q['parts'],q['shape']=='tall')

    def test_same_pose_intersection(self):
        prior = study.read('project/nine-place.json')['rows']
        for row in self.data['standing']:
            past = row['pastIndices']
            self.assertEqual(len(set(past)),row['posesPastWall'])
            self.assertNotIn(0,past)
            self.assertTrue(set(past)<=set(range(51)))
            for v in ('front-compact','front-wide'):
                ref, = [r for r in prior if r['shape']==row['shape'] and r['variant']==v]
                ids = ref['hitPoseIndices'][str(row['mesh'])]
                kept = sum(i in ids and i not in past for i in range(51))
                self.assertEqual(row['frontConflicts'][v],dict(total=len(ids),within=kept,
                                                              past=len(ids)-kept))


if __name__=='__main__':
    unittest.main()
