"""Independent discrete checks for the saved swept occupancy masks."""
from functools import lru_cache
from itertools import combinations, product
from math import prod
from pathlib import Path
import subprocess
import unittest

from scripts.nine_sweep_map_solver import solve


ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=8)
def slabs(dims):
    """Encode each axis interval as a bit mask of all cells it contains."""
    result = []
    for axis,n in enumerate(dims):
        planes = [0]*n
        stride = prod(dims[:axis])
        for i in range(prod(dims)):
            planes[i//stride % n] |= 1 << i
        result.append([(a,b,sum(planes[a:b])) for a,b in combinations(range(n+1),2)])
    return result


def component_size(dims, blocked):
    # Merge neighbouring cells one edge at a time, never across row boundaries.
    nx,ny,nz = dims
    groups = {}
    for z,y,x in product(range(nz),range(ny),range(nx)):
        i = x+nx*(y+ny*z)
        if i in blocked:
            continue
        groups[i] = {i}
        for coord,step in ((x,1),(y,nx),(z,nx*ny)):
            if coord and i-step in groups:
                a,b = groups[i],groups[i-step]
                if a is b:
                    continue
                if len(a)<len(b):
                    a,b = b,a
                a.update(b)
                for j in b:
                    groups[j] = a
    return max(map(len,groups.values()),default=0)


def exhaustive(dims, blocked, mm):
    """Try all cuboids, including translations of equally large solutions."""
    blocked = set(blocked)
    mask = sum(1<<i for i in blocked)
    best = dict(cells=0,lo=None,hi=None,ties=0)
    cube = dict(best,sideCells=0)
    for (x,X,mx),(y,Y,my),(z,Z,mz) in product(*slabs(dims)):
        if mask & mx & my & mz:
            continue
        n = (X-x)*(Y-y)*(Z-z)
        for target in (best,cube) if X-x==Y-y==Z-z else (best,):
            if n < target['cells']:
                continue
            lo,hi = [x,y,z],[X,Y,Z]
            if n > target['cells']:
                target.update(cells=n,lo=lo,hi=hi,ties=0)
                if target is cube:
                    cube['sideCells'] = X-x
            elif (lo,hi) < (target['lo'],target['hi']):
                target.update(lo=lo,hi=hi)
            target['ties'] += 1
    for item in (best,cube):
        item['litres'] = item['cells']*mm**3/1e6
    return dict(freeCells=prod(dims)-len(blocked),largestComponentCells=component_size(dims,blocked),
                box=best,cube=cube)


class MapChecks(unittest.TestCase):
    def check_solution(self, dims, blocked, mm, actual):
        expected = exhaustive(tuple(dims),blocked,mm)
        for name in ('box','cube'):
            self.assertAlmostEqual(actual[name]['litres'], expected[name]['litres'], places=10)
            expected[name]['litres'] = actual[name]['litres']
        self.assertEqual(actual, expected)

    def test_all_two_by_two_by_two_masks(self):
        dims = [2,2,2]
        for bits in range(256):
            blocked = [i for i in range(8) if bits & (1<<i)]
            with self.subTest(bits=bits):
                self.check_solution(dims,blocked,12.5,solve(dims,blocked,12.5))

    def test_asymmetric_and_degenerate_axes(self):
        for dims,blocked in (([3,2,4],[0,4,9,11,15,17]),([1,6,1],[2,3]),([4,2,3],[]),
                             ([5,2,2],[2,7,12,17]),([2,1,3],[0,3,4])):
            self.check_solution(dims,blocked,50,solve(dims,blocked,50))

    def test_invalid_grid(self):
        for dims,blocked,mm in (([2,2],[],10),([0,2,2],[],10),([2,2,2],[1,1],10),
                                ([2,2,2],[8],10),([2,2,2],[-1],10),([2,2,2],[],float('nan')),
                                ([2,2,2],[],0),([2,2,2],[1.5],10)):
            with self.assertRaises(ValueError):
                solve(dims,blocked,mm)

    def test_triangle_and_enclosed_cell(self):
        js = (ROOT/'scripts/nine_sweep_map.js').read_text(encoding='utf-8')
        code = js.split('function evaluate(p){')[0] + r"""
const carried=require('./desk/carried'),assert=require('node:assert/strict');
const frame={center:[3,-10,11],axes:[[0,0,1],[0,1,0],[-1,0,0]],step:2};
const points=vs=>vs.flatMap(([x,y,z])=>[3-2*z,-10+2*y,11+2*x]);
const hits=new Set(),possible=new Set();
mark({positions:points([[15.2,11.1,7.6],[15.6,11.4,7.3],[15.3,11.7,7.2]]),
      indices:[0,1,2]},frame,0,hits,possible);
assert.deepEqual([...hits],[1535]);
hits.clear();
// A closed tube surrounds the middle cell. Its faces touch only the outer 26 cells.
const vs=[.1,2.9].flatMap(z=>[[.1,.1,z],[2.9,.1,z],[2.9,2.9,z],[.1,2.9,z]]);
const indices=[];
for(let i=0;i<4;i++){
  const j=(i+1)%4;
  indices.push(i,j,i+4,i+4,j,j+4);
}
mark({positions:points(vs),indices},frame,4,hits,possible);
assert.deepEqual([...possible],[1+16+192]);
assert.equal(hits.size,26);
assert.ok(!hits.has(1+16+192));
"""
        result = subprocess.run(['node','-e',code], cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_archived_masks(self):
        from scripts import nine_sweep_map as survey
        report = survey.read(survey.OUTPUT)
        self.assertEqual(report['sources'], survey.sources())
        dims,step = report['dims'],report['stepMm']
        self.assertEqual(dims, [16,12,8])
        self.assertEqual(report['offsets'], [-8,-6,0])
        self.assertAlmostEqual((6*step)**3/1e6, survey.read('project/nine-elevation.json')['reserveL'])
        self.assertCountEqual([r['shape'] for r in report['rows']], ['short','middle','tall'])
        for field in ('physicalFit','wallClearance','continuousSweep'):
            self.assertIsNone(report[field])
        extra = [(v['clip'],v['frame']) for v in report['extraFrames']]
        self.assertEqual(len(extra), len(set(extra)))
        self.assertEqual(len(extra)+51, report['poses'])
        hand = survey.read('project/nine-hand-review.json')
        original,common,surfaces = set(),set(),set()
        for row in report['rows']:
            blocked = set()
            self.assertEqual(set(row['byMesh']), {'28','56'})
            for mesh,v in row['byMesh'].items():
                for label,indices in v.items():
                    size = report['poses'] if label=='control' else prod(dims)
                    self.assertEqual(indices, sorted(set(indices) & set(range(size))))
                # Reconstruct controls from the independent hand-window replay.
                events, = [r['events'] for r in hand['rows']
                           if (r['shape'],str(r['mesh']))==(row['shape'],mesh)]
                hits = {(e['clip'],e['frame']+d) for e in events for ds in e['hitOffsets'].values() for d in ds}
                indices = {e['index'] for e in events}
                indices.update(i for i,frame in enumerate(extra,51) if frame in hits)
                self.assertEqual(sorted(indices), v['control'])
                certain = set(v['body']) | set(v['gear']) | set(v['harness'])
                self.assertFalse(set(v['body']) & set(v['possibleOnly']))
                self.assertEqual(sorted(certain | set(v['possibleOnly'])), v['blocked'])
                self.assertTrue(set(v['first51']) <= set(v['blocked']))
                surfaces.update(certain)
                original.update(v['first51'])
                blocked.update(v['blocked'])
            self.assertEqual(sorted(blocked), row['blocked'])
            self.check_solution(dims,blocked,step,row['solution'])
            common.update(blocked)
        for key,mask in (('original',original),('common',common),('withoutContainment',surfaces)):
            self.assertEqual(sorted(mask), report[key]['blocked'])
            self.check_solution(dims,mask,step,report[key]['solution'])
