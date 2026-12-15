"""Offline controls for the trimmed shared pairs on the original grid."""
from hashlib import sha256
from itertools import combinations
import json
from math import ceil
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/f'nine-{name}.json').read_bytes())


def components(points):
    """Compare every pair for a shared face, independent of linear grid indexing."""
    groups = {p:{p} for p in points}
    for p,q in combinations(points,2):
        if abs(p[0]-q[0])+abs(p[1]-q[1])+abs(p[2]-q[2])!=1:
            continue
        a,b = groups[p],groups[q]
        if a is b:
            continue
        if len(a)<len(b):
            a,b = b,a
        a.update(b)
        for point in b:
            groups[point] = a
    unique = {id(group):group for group in groups.values()}
    return sorted(unique.values(),key=lambda group:(-len(group),min(group)))


class Projection(unittest.TestCase):
    def test_duplicate_contacts_are_not_duplicate_drawings(self):
        from scripts.nine_region_trim import causes
        # The same drawing touches both halves and repeats its hit in a later pose.
        hits = [(1,0,dict(body=(1<<0)|(1<<7)),None),(1,1,dict(body=1),None),
                (2,1,dict(harness=(1<<7)|(1<<3)),None)]
        selection = dict(removedCells=[[0,0,0],[3,0,0]],cells=[[1,0,0]])
        result = causes(hits,{1,2},dict(dims=[8,1,1]),selection)
        self.assertEqual(result['drawingsPerRemovedPair'],[2,1])
        self.assertEqual(result['groups']['body'],dict(pairs=1,drawings=1))
        self.assertEqual(result['groups']['all'],dict(pairs=2,drawings=2))
        self.assertEqual(result['poses'][1],dict(pose=1,pairs=2,drawings=2))

    def test_either_side_and_duplicate_hits(self):
        from scripts.nine_region_trim import subset
        # Removing the bridge at x=2 leaves a two-cell run and an isolated cell.
        # The diagonal neighbour at (2,1,0) shares no face with the run.
        region = dict(dims=[10,2,1],offsets=[-5,-1,-.5],originMm=[0,0,0],stepMm=10,
                      cells=[[0,0,0],[1,0,0],[2,0,0],[2,1,0]])
        for mask in (1<<2,1<<7,(1<<2)|(1<<7)):
            r = subset(region,mask)
            self.assertEqual(r['removedCells'],[[2,0,0]])
            self.assertEqual(r['cells'],[[0,0,0],[1,0,0]])
            self.assertEqual(r['orphanCells'],1)
            self.assertAlmostEqual(r['perSideL'],.002)


class Trim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = read('region')
        cls.joint = read('region-joint')
        cls.report = read('region-trim')
        cls.original = set(map(tuple,cls.old['cells']))
        cls.removed = set(map(tuple,cls.report['removedCells']))
        cls.kept = set(map(tuple,cls.report['cells']))

    def test_largest_component(self):
        self.assertEqual(len(self.original),881)
        self.assertEqual(len(self.removed),len(self.report['removedCells']))
        self.assertEqual(len(self.kept),len(self.report['cells']))
        self.assertTrue(self.removed <= self.original)
        self.assertTrue(self.kept.isdisjoint(self.removed))
        parts = components(self.original-self.removed)
        self.assertEqual(self.kept,parts[0])
        self.assertEqual(self.report['orphanCells'],sum(map(len,parts[1:])))
        self.assertEqual(sum(map(len,parts))+len(self.removed),len(self.original))

    def test_retained_cells_in_both_halves(self):
        for k in ('dims','stepMm','originMm','offsets'):
            self.assertEqual(self.report[k],self.old[k])
        nx,ny,nz = self.old['dims']
        blocked = int(read('direct-field')['blockedHex'],16)
        for x,y,z in self.kept:
            self.assertTrue(0<x<nx//2 and 0<y<ny-1 and 0<z<nz-1)
            for i in (x,nx-1-x):
                cell = i+nx*(y+ny*z)
                # Preserve the original one-face layer on both sides of the mirror.
                for shift in (0,-1,1,-nx,nx,-nx*ny,nx*ny):
                    self.assertFalse(blocked>>(cell+shift)&1)

    def test_volume(self):
        unit = self.report['stepMm']**3/1e6
        self.assertEqual(self.report['cellsPerSide'],len(self.kept))
        self.assertAlmostEqual(self.report['perSideL'],len(self.kept)*unit,places=11)
        self.assertEqual(self.report['demandCells'],338)
        self.assertEqual(self.report['roomCells'],len(self.kept)-338)
        needs = [r for r in self.old['comparisons'] if r['carriedM']==10 and r['cellsPerSide']==338]
        self.assertEqual(len(needs),2)
        for r in needs:
            self.assertEqual(ceil(r['perSideL']/unit),338)
            self.assertEqual(len(self.kept)>=338,self.report['perSideL']>=r['perSideL'])

    def test_prior_exclusions(self):
        complete = read('region-complete')
        self.assertEqual(complete['poses'],self.joint['poses'])
        self.assertEqual(len(complete['poses']),60)
        d = self.report['details']
        self.assertEqual(d['frames'],sum(r['all']['surface'] for r in complete['rows'][:-1]))
        self.assertLessEqual(d['meshFrames'],2*d['frames'])
        self.assertTrue(d['meshFrames']<=d['cellTests']<=2*len(self.original)*d['meshFrames'])
        self.assertTrue(d['cellTests']<=sum(d['queries'].values())<=18*d['cellTests'])
        for key in ('inside','unresolved'):
            self.assertLessEqual(d[key],d['queries'][key])
        # Mirroring a left and a right exclusion onto the same cell counts once.
        self.assertGreaterEqual(len(self.removed),max(d['leftSurface'],d['rightSurface']))
        self.assertLessEqual(len(self.removed),sum(d[k] for k in
                             ('leftSurface','rightSurface','inside','unresolved')))

    def test_cause_map(self):
        complete = read('region-complete')
        full = self.report['diagnosis']['all']
        subset = self.report['diagnosis']['eligible']
        self.assertEqual(self.report['surveyPoses'],60)
        self.assertEqual(full['groups']['all']['drawings'],complete['rows'][-1]['all']['surface'])
        self.assertEqual(subset['groups']['all']['drawings'],self.joint['rows']['all']['missStorage'])
        for key in ('left','right','body','ends','harness','gear'):
            self.assertEqual(full['groups'][key]['drawings'],complete['rows'][-1]['all'][key])
        for key in ('left','right'):
            self.assertEqual(full['groups'][key]['pairs'],self.report['details'][key+'Surface'])
        for record in (full,subset):
            groups = record['groups']
            weights = record['drawingsPerRemovedPair']
            active = []
            for point,weight in zip(self.report['removedCells'],weights,strict=True):
                self.assertTrue(0<=weight<=groups['all']['drawings'])
                if weight:
                    active.append(point)
            self.assertEqual(len(active),groups['all']['pairs'])
            self.assertEqual([[min(v),max(v)] for v in zip(*active)],record['cellRange'])
            outer = sum(p[0]<self.old['dims'][0]//4 for p in active)
            self.assertEqual(groups['outer']['pairs'],outer)
            self.assertEqual(groups['inner']['pairs'],len(active)-outer)
            self.assertGreaterEqual(sum(weights),groups['all']['drawings'])
            for field in ('pairs','drawings'):
                for names in (('body','ends','harness','gear'),('left','right'),('outer','inner')):
                    counts = [groups[k][field] for k in names]
                    self.assertTrue(max(counts)<=groups['all'][field]<=sum(counts))
        for key,counts in subset['groups'].items():
            for field in ('pairs','drawings'):
                self.assertLessEqual(counts[field],full['groups'][key][field])
        for a,b in zip(subset['drawingsPerRemovedPair'],full['drawingsPerRemovedPair'],strict=True):
            self.assertLessEqual(a,b)
        for a,b,prior in zip(subset['poses'],full['poses'],complete['rows'][:-1],strict=True):
            self.assertEqual((a['pose'],b['pose']),(prior['pose'],prior['pose']))
            self.assertEqual(b['drawings'],prior['all']['surface'])
            for field in ('pairs','drawings'):
                self.assertTrue(0<=a[field]<=b[field]<=full['groups']['all'][field])

    def test_frozen_balance_control(self):
        stance, = [r for r in read('region-stance')['rows'] if r['case']=='joint']
        for group,cohort in (('all','geometry'),('prior','prior108')):
            old = self.joint['rows'][group]
            new = self.report['rows'][group]
            self.assertEqual(new['drawings'],old['drawings'])
            self.assertEqual(new['previousJoint'],old['joint60'])
            self.assertEqual(new['geometry60'],old['geometry60'])
            self.assertEqual(new['storage60'],new['drawings'])
            self.assertEqual(new['matched60'],new['geometry60'])
            self.assertEqual(new['referenceJoint'],new['previousJoint']+new['recovered'])
            self.assertTrue(0<=new['recovered']<=old['missStorage'])
            # The prior 60 poses left the 51-pose baseline geometry set unchanged.
            self.assertEqual(old['geometry51'],old['geometry60'])
            self.assertEqual(new['referenceJoint'],stance[cohort]['pass60'])
        for k in ('physicalFit','actualPacking','loadedMotion','adjustmentVerified'):
            self.assertIsNone(self.report[k])
        for path in ('project/nine-region.json','project/nine-region-joint.json','scripts/nine_region_trim.py'):
            self.assertEqual(self.report['sources'][path],sha256((ROOT/path).read_bytes()).hexdigest())
